#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{8C3E5D1A-6F2B-4B7E-9A41-5F0C2D7E9B13}
AppName=Foto-Uploader
AppVersion={#AppVersion}
AppVerName=Foto-Uploader {#AppVersion}
AppPublisher=giudicea
AppPublisherURL=https://github.com/giudicea/fenix-x7-pictures
DefaultDirName={userpf}\Foto-Uploader
DefaultGroupName=Foto-Uploader
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\output
OutputBaseFilename=Foto-Uploader-Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\Foto-Uploader.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
LicenseFile=..\LICENSE

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "Symbol auf dem Desktop anlegen"; GroupDescription: "Zusätzliche Symbole:"

[Files]
Source: "..\stage\*"; DestDir: "{app}"; Excludes: "einstellungen.ini"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\stage\einstellungen.ini"; DestDir: "{app}"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{group}\Foto-Uploader"; Filename: "{app}\Foto-Uploader.exe"
Name: "{group}\Foto-Uploader deinstallieren"; Filename: "{uninstallexe}"
Name: "{userdesktop}\Foto-Uploader"; Filename: "{app}\Foto-Uploader.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Foto-Uploader.exe"; Description: "Foto-Uploader jetzt starten"; Flags: nowait postinstall skipifsilent

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\jre"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\.uploader"
Type: filesandordirs; Name: "{app}\resources\photos"
Type: filesandordirs; Name: "{app}\vorschau"
Type: filesandordirs; Name: "{app}\bin"
Type: files; Name: "{app}\source\PhotoData.mc"
