#define MyAppName "CYBER V.0.3"
#define MyAppVersion "0.3"
[Setup]
AppId={{A53D75C3-E1AA-46E2-8E7C-A2BB78B6A001}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=CYBER
AppPublisherURL=https://github.com/smarthome94000/cyber-convertor
DefaultDirName={localappdata}\Programs\CYBER
DefaultGroupName=CYBER
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=release
OutputBaseFilename=CYBER-V.{#MyAppVersion}-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\CYBER.exe
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"
[Files]
Source: "dist\CYBER\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "install-engines.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "THIRD-PARTY.md"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\CYBER"; Filename: "{app}\CYBER.exe"
Name: "{autodesktop}\CYBER"; Filename: "{app}\CYBER.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\CYBER.exe"; Description: "Launch CYBER"; Flags: nowait postinstall skipifsilent
