#define MyAppName "Survey Operations Toolkit"
#ifndef MyAppVersion
#define MyAppVersion "1.0.8"
#endif
#define MyAppPublisher "MA Software"
#define MyAppExeName "Survey Operations Toolkit.exe"
#ifndef AppSourceDir
#define AppSourceDir "dist\Survey Operations Toolkit"
#endif

[Setup]
AppId={{B8E0F3F0-8C6B-4E84-9A72-1A2B3C4D5E6F}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=dist
OutputBaseFilename=Survey_Operations_Toolkit_{#MyAppVersion}_Windows_Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\assets\app.ico
SetupIconFile=assets\app.ico

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Files]
Source: "{#AppSourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; AppUserModelID: "MASoftware.SurveyOperationsToolkit"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; AppUserModelID: "MASoftware.SurveyOperationsToolkit"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
