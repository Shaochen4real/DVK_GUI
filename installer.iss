; Inno Setup Script for DVK GUI
; This script creates a Windows installer for the application

#define MyAppName "DVK GUI"
#define MyAppVersion "1.2.0"
#define MyAppPublisher "Mengqing Wang and Shaochen Hu"
#define MyAppExeName "DVKGUI.exe"
#define MyAppURL ""
#define TaskbarID "PPML.DVK.GUI"

#ifndef AppSource
  #define AppSource "dist\dvk\app.dist"
#endif

[Setup]
; Application information
AppId={{6DD6A424-46E1-45B9-A430-3F08894E2216}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; Installation directories
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes

; Output settings
OutputDir=dist
OutputBaseFilename=DVK_GUI_Setup_{#MyAppVersion}_x64
SetupIconFile=icon\DVKlogo.ico

; Compression settings
Compression=lzma2/max
SolidCompression=yes
LZMAUseSeparateProcess=yes

; Installer appearance
WizardStyle=modern
WizardSizePercent=100

; Privileges
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

; Uninstaller
Uninstallable=not IsVerifyBuild
CreateUninstallRegKey=not IsVerifyBuild
UninstallDisplayIcon={app}\DVKlogo.ico
UninstallDisplayName={#MyAppName}

; Architecture
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

#if FileExists(AppSource + "\_internal\PySide6\plugins\tls\qschannelbackend.dll")
[InstallDelete]
; In-place upgrades otherwise retain the old Qt OpenSSL plugin and its DLLs.
Type: files; Name: "{app}\_internal\PySide6\plugins\tls\qopensslbackend.dll"
Type: files; Name: "{app}\_internal\libssl-3-x64.dll"
Type: files; Name: "{app}\_internal\libcrypto-3-x64.dll"
#endif

[Files]
; Include the complete standalone application.
Source: "{#AppSource}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

Source: "icon\DVKlogo.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\DVKlogo.ico"; AppUserModelID: "{#TaskbarID}"; Check: not IsVerifyBuild
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"; Check: not IsVerifyBuild
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\DVKlogo.ico"; AppUserModelID: "{#TaskbarID}"; Tasks: desktopicon; Check: not IsVerifyBuild

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[Code]
function IsVerifyBuild: Boolean;
begin
  Result := ExpandConstant('{param:VERIFYBUILD|0}') = '1';
end;
