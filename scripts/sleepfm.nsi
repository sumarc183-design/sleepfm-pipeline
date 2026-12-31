Unicode true
RequestExecutionLevel user
SetCompressor zlib
!include "MUI2.nsh"
!include "x64.nsh"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\SleepFM-Recherche"
Name "SleepFM Recherche"
OutFile "${WORK}\SleepFM-Setup-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\SleepFM-Recherche"
BrandingText "SleepFM  |  Prototype de recherche"
!define MUI_WELCOMEPAGE_TITLE "Installer SleepFM Recherche"
!define MUI_WELCOMEPAGE_TEXT "Étude locale des stades du sommeil.$\r$\n$\r$\nPrototype de recherche interne pour Windows x64. Ne pas utiliser pour le diagnostic ou les soins.$\r$\n$\r$\nPython et les modèles sont inclus. Aucune connexion requise."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!define MUI_UNCONFIRMPAGE_TEXT_TOP "Fermez SleepFM avant de continuer. Les sessions, les modèles adaptés, l’échelle de l’oxymètre et le journal restent dans $LOCALAPPDATA\SleepFM-Recherche."
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "French"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK "Windows 64 bits requis." /SD IDOK
    Abort
  ${EndIf}
FunctionEnd

Section
  SetShellVarContext current
  IfFileExists "$INSTDIR\Desinstaller.exe" 0 +3
    MessageBox MB_OK "Désinstallez la version précédente avant de continuer." /SD IDOK
    Abort
  IfFileExists "$INSTDIR\app\runtime\*.*" 0 +3
    MessageBox MB_OK "Dossier d’installation déjà utilisé." /SD IDOK
    Abort
  SetOutPath "$INSTDIR\app"
  File /r /x include "${WORK}\app\*"
  WriteUninstaller "$INSTDIR\Desinstaller.exe"
  IfSilent done
  CreateShortcut "$SMPROGRAMS\SleepFM Recherche.lnk" "$INSTDIR\app\runtime\pythonw.exe" '-I -B "$INSTDIR\app\scripts\sleepfm_desktop.py"'
  WriteRegStr HKCU "${KEY}" "DisplayName" "SleepFM Recherche"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Desinstaller.exe"'
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
  done:
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  ReadRegStr $0 HKCU "${KEY}" "InstallLocation"
  StrCmp $0 "$INSTDIR" 0 keep
    Delete "$SMPROGRAMS\SleepFM Recherche.lnk"
    DeleteRegKey HKCU "${KEY}"
  keep:
  !include "${WORK}\remove.nsh"
  RMDir "$INSTDIR\app"
  Delete "$INSTDIR\Desinstaller.exe"
  RMDir "$INSTDIR"
SectionEnd
