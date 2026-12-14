using LocalExile.Client.Sdk;
using LocalExile.Client.Sdk.Addresses;
using LocalExile.Client.Sdk.Engine;
using LocalExile.Client.Sdk.Raw;

namespace Foreknowledge.Client;

/// <summary>
/// The client half of "Ignore all level requirements" for skill gems. The client works out a gem's level requirement
/// itself, from its own gem data (GrantedEffectStatSetsPerLevel PlayerLevelReq at the gem's level), in
/// <c>0x142476ac0</c> (RVA <c>0x2476ac0</c>, the same in 3.29.3c and 3.29.3d): with it above the character's level it
/// draws the gem red ("Requires Level 70") and refuses to socket it. While the local player wears Foreknowledge, a
/// post-hook makes that function answer 0. Attribute requirements are computed separately (<c>0x142476710</c>) and stay.
/// The server half waives the same requirement on the server (GameEvents.RequirementLevel).
/// </summary>
public sealed class ForeknowledgeClientMod : IClientMod
{
    const string GemLevelRequirementSymbol = "items.gem_level_requirement";
    const ulong GemLevelRequirementRva = 0x2476AC0UL;
    // mov [rsp+8], rbx; push rdi; sub rsp, 0x80; mov rax, [rcx+8]
    const string GemLevelRequirementBytes = "48895c2408574881ec80000000488b41";

    // The amulet slot's inventory id: the server's PlayerInventories.Amulet row (5) + 1, as the item messages carry it.
    const uint AmuletInventory = 6;
    const float RecheckSeconds = 0.25f;

    IClientContext? _context;
    IDisposable? _hook;
    volatile bool _wearing;
    float _sinceCheck = RecheckSeconds;

    public void Load(IClientContext context)
    {
        _context = context;
        var addresses = context.Addresses;
        nint target;
        string bytes = GemLevelRequirementBytes;
        if (addresses.TryGetEntry(GemLevelRequirementSymbol, out AddressEntry? entry) && entry is { IsVerified: true }
            && addresses.TryResolveAddress(GemLevelRequirementSymbol, out nint resolved) && resolved != nint.Zero)
        {
            target = resolved;
            if (!string.IsNullOrWhiteSpace(entry.ExpectedBytes)) bytes = entry.ExpectedBytes;
        }
        else if (addresses.Build is ClientBuildId.Build3293d or ClientBuildId.Build3293c && addresses.ImageBase != nint.Zero)
            target = unchecked((nint)((ulong)addresses.ImageBase + GemLevelRequirementRva));
        else
        {
            context.Logger.Warn($"Foreknowledge: unsupported client build '{addresses.BuildVersion}'; gems keep their level requirements in the client.");
            return;
        }

        try
        {
            _hook = context.Raw.InstallHookChain(target, bytes, HookPhase.Post, OnGemLevelRequirement);
            context.Game.Frame += OnFrame;
            context.Logger.Info($"Foreknowledge: gem level requirement hook armed at 0x{(ulong)target:X} ({addresses.BuildVersion}).");
        }
        catch (Exception ex)
        {
            _hook?.Dispose();
            _hook = null;
            context.Logger.Error("Foreknowledge: could not hook the gem level requirement; gems keep it in the client.", ex);
        }
    }

    public void Unload()
    {
        if (_context is { } context) context.Game.Frame -= OnFrame;
        Interlocked.Exchange(ref _hook, null)?.Dispose();
        _wearing = false;
        _context = null;
    }

    void OnGemLevelRequirement(HookContext ctx)
    {
        if (_wearing) ctx.ReturnValue = 0;
    }

    void OnFrame(float delta)
    {
        _sinceCheck += delta;
        if (_sinceCheck < RecheckSeconds || _context is not { } context) return;
        _sinceCheck = 0;
        bool wearing = false;
        try
        {
            if (context.Game.Lifecycle.IsConnected)
            {
                var inventory = context.Game.Inventory;
                foreach (var item in inventory.GetInventoryItems(AmuletInventory))
                {
                    if (item.EntityHandle == nint.Zero) continue;
                    foreach (var mod in inventory.GetItemMods(item.EntityHandle))
                        if (mod.Hash16 == ForeknowledgeIds.ModHash) { wearing = true; break; }
                    if (wearing) break;
                }
            }
        }
        catch (Exception ex)
        {
            context.Logger.Debug($"Foreknowledge: could not read the amulet slot: {ex.Message}");
        }
        if (wearing != _wearing)
        {
            _wearing = wearing;
            context.Logger.Info(wearing ? "Foreknowledge: worn; gems ignore their level requirements."
                : "Foreknowledge: not worn; gems have their level requirements.");
        }
    }
}
