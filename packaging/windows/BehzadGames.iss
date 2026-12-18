#define MyAppName "مجموعه بازی‌های بهزاد"
[Setup]
AppId={{755537F9-B012-45CD-BEB0-0AE0045638ED}
AppName={#MyAppName}
AppVersion=1.27.0
AppPublisher=Behzad Games
DefaultDirName={autopf}\Behzad Games
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\..\release
OutputBaseFilename=BehzadGames-1.27.0-Setup-x64
SetupIconFile=..\..\assets\app.ico
UninstallDisplayIcon={app}\BehzadGames.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
ShowLanguageDialog=no
[Languages]
Name: "fa"; MessagesFile: "compiler:Default.isl,Persian.isl"
[LangOptions]
LanguageName=فارسی
LanguageID=$0429
RightToLeft=yes
DialogFontName=Tahoma
[Tasks]
Name: "desktopicon"; Description: "ساخت میانبر روی میز کار"; Flags: checkedonce
Name: "lan"; Description: "اجازه اتصال بازی در شبکه خصوصی محلی (اختیاری)"; Flags: unchecked
[Files]
Source: "..\..\dist\BehzadGames\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\BehzadGames.exe"
Name: "{group}\حذف مجموعه بازی‌های بهزاد"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\BehzadGames.exe"; Tasks: desktopicon
[Run]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\firewall.ps1"""; Tasks: lan; Flags: runhidden waituntilterminated; StatusMsg: "تنظیم دسترسی شبکه خصوصی..."
Filename: "{app}\BehzadGames.exe"; Description: "اجرای مجموعه بازی‌های بهزاد"; Flags: nowait postinstall skipifsilent runasoriginaluser
[UninstallRun]
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\firewall.ps1"" -Remove"; Flags: runhidden waituntilterminated; RunOnceId: "BehzadRemoveFirewall"
