// Shared by the server half (Server/Foreknowledge.cs) and the client half (Client/), so the two cannot drift. Each value
// must match client-assets/patches/foreknowledge.datpatch.json.
public static class ForeknowledgeIds
{
    /// <summary>Mods.dat HASH16 of ForeknowledgeIgnoreLevelRequirementsUnique__1, the amulet's modifier.</summary>
    public const ushort ModHash = 29038;

    /// <summary>The character level the wearer counts as for level requirements: the highest a character can reach.</summary>
    public const int RequirementLevel = 100;
}
