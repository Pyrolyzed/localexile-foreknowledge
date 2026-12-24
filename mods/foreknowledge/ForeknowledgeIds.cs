// Shared by the server half (Server/Foreknowledge.cs) and the client half (Client/), so the two cannot drift. Each value
// must match client-assets/patches/foreknowledge.datpatch.json.
public static class ForeknowledgeIds
{
    /// <summary>Mods.dat HASH16 of ForeknowledgeIgnoreLevelRequirementsUnique__1, the amulet's modifier.</summary>
    /// <remarks>The last value of a run of 13 no stock row uses (3558-3570): LECE gives other mods' rows the next free
    /// hash upwards, so it is the least likely to be taken. Until 1.1.1 it was 29038, which EXciting Items' rows can get.</remarks>
    public const ushort ModHash = 3570;

    /// <summary>The character level the wearer counts as for level requirements: the highest a character can reach.</summary>
    public const int RequirementLevel = 100;
}
