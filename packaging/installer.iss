#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{8C3E5D1A-6F2B-4B7E-9A41-5F0C2D7E9B13}
AppName=Foto-Uploader
AppVersion={#AppVersion}
AppVerName=Foto-Uploader {#AppVersion}
AppPublisher=4inzOoalGown
AppPublisherURL=https://github.com/4inzOoalGown/fenix-x7-pictures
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
ShowLanguageDialog=auto

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"

[CustomMessages]
en.DesktopIcon=Create a desktop shortcut
de.DesktopIcon=Symbol auf dem Desktop anlegen
es.DesktopIcon=Crear un acceso directo en el escritorio
fr.DesktopIcon=Créer un raccourci sur le bureau
en.ExtraIcons=Additional shortcuts:
de.ExtraIcons=Zusätzliche Symbole:
es.ExtraIcons=Accesos directos adicionales:
fr.ExtraIcons=Raccourcis supplémentaires :
en.StartNow=Start Foto-Uploader now
de.StartNow=Foto-Uploader jetzt starten
es.StartNow=Iniciar Foto-Uploader ahora
fr.StartNow=Lancer Foto-Uploader maintenant
en.Uninstall=Uninstall Foto-Uploader
de.Uninstall=Foto-Uploader deinstallieren
es.Uninstall=Desinstalar Foto-Uploader
fr.Uninstall=Désinstaller Foto-Uploader

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; GroupDescription: "{cm:ExtraIcons}"

[Files]
Source: "..\stage\*"; DestDir: "{app}"; Excludes: "einstellungen.ini"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\stage\einstellungen.ini"; DestDir: "{app}"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{group}\Foto-Uploader"; Filename: "{app}\Foto-Uploader.exe"
Name: "{group}\{cm:Uninstall}"; Filename: "{uninstallexe}"
Name: "{userdesktop}\Foto-Uploader"; Filename: "{app}\Foto-Uploader.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Foto-Uploader.exe"; Description: "{cm:StartNow}"; Flags: nowait postinstall skipifsilent

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\jre"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\.uploader"
Type: filesandordirs; Name: "{app}\ConnectIQ"
Type: filesandordirs; Name: "{app}\resources\photos"
Type: filesandordirs; Name: "{app}\vorschau"
Type: filesandordirs; Name: "{app}\bin"
Type: files; Name: "{app}\source\PhotoData.mc"
Type: files; Name: "{app}\face\source\FaceData.mc"
Type: filesandordirs; Name: "{app}\face\resources\photos"
