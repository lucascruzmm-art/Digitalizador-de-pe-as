#ifndef AppVersion
#define AppVersion "1.4.29"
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
SetupIconFile=..\dist\RoboSisbajud\recursos\robo_sisbajud.ico
UninstallDisplayIcon={app}\recursos\robo_sisbajud.ico
[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
[Files]
Source: "..\dist\RoboSisbajud\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Tasks]
Name: desktopicon; Description: Criar ícone na Área de Trabalho; Flags: checkedonce
[Icons]
Name: "{userprograms}\Robô Sisbajud"; Check: CriarAtalhoMenu; IconFilename: "{app}\recursos\robo_sisbajud.ico"; Filename: "{app}\RoboSisbajud.exe"
Name: "{userdesktop}\Robô Sisbajud"; Filename: "{app}\RoboSisbajud.exe"; IconFilename: "{app}\recursos\robo_sisbajud.ico"; Tasks: desktopicon; Check: CriarAtalhoDesktop
[Run]
Filename: "{app}\RoboSisbajud.exe"; Description: Abrir Robô Sisbajud; Flags: nowait postinstall skipifsilent

[Code]
function CriarAtalhoDesktop: Boolean;
begin
  Result := not FileExists(ExpandConstant('{userdesktop}\Robô Sisbajud.lnk'));
end;
function CriarAtalhoMenu: Boolean;
begin
  Result := not FileExists(ExpandConstant('{userprograms}\Robô Sisbajud.lnk'));
end;
procedure CurStepChanged(CurStep: TSetupStep);
var Codigo: Integer;
begin
  if CurStep = ssPostInstall then
    Exec(ExpandConstant('{app}\python\python.exe'), '-I -B "' + ExpandConstant('{app}\aplicativo\instalador_atalhos.py') + '" --base "' + ExpandConstant('{app}') + '"', '', SW_HIDE, ewWaitUntilTerminated, Codigo);
end;
