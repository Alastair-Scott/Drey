using UnrealBuildTool;

public class Drey : ModuleRules
{
    public Drey(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(new[] { "CoreOnline", "Niagara", "AIModule", "NavigationSystem", "MeshDescription", "StaticMeshDescription" });
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "HairStrandsCore", "InputCore", "UMG", "Slate", "SlateCore" });
    }
}
