using UnrealBuildTool;
using System.Collections.Generic;

public class DreyTarget : TargetRules
{
    public DreyTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("Drey");
    }
}
