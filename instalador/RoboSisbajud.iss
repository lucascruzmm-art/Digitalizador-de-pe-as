#ifndef AppVersion
#define AppVersion "1.4.1"
#endif
[Setup]
AppId={{996B6D66-36C1-41B0-9755-C1F919A40D60}
AppName=Robô Sisbajud
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\RoboSisbajud
DefaultGroupName=Robô Sisbajud
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
OutputBaseFilename=Instalar_Robo_Sisbajud_{#AppVersion}
Compression=lzma2
SolidCompression=yes
OutputDir=..\dist\instalador
CloseApplications=no
SetupLogging=yes
SetupIconFile=..\dist\RoboSisbajud\robo.ico
UninstallDisplayIcon={app}\robo.ico
[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
[Files]
Source: "..\dist\RoboSisbajud\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Tasks]
Name: desktopicon; Description: Criar ícone na Área de Trabalho; Flags: checkedonce
[Icons]
Name: "{userprograms}\Robô Sisbajud"; IconFilename: "{app}\robo.ico"; Filename: "{app}\python\pythonw.exe"; Parameters: "-I -B ""{app}\iniciar_instalado.py"""
Name: "{userdesktop}\Robô Sisbajud"; Filename: "{app}\python\pythonw.exe"; Parameters: "-I -B ""{app}\iniciar_instalado.py"""; IconFilename: "{app}\robo.ico"; Tasks: desktopicon
[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-I -B ""{app}\iniciar_instalado.py"""; Description: Abrir Robô Sisbajud; Flags: nowait postinstall skipifsilent
