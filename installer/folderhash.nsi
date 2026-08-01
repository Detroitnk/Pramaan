; FolderHash Desktop -- NSIS installer script (Version 1.9.0)
; Builds an EXE installer from the PyInstaller output in dist\FolderHash.
; See .ai-docs/WINDOWS_PACKAGING.md.

!define APP_NAME "Pramaan"
!ifndef APP_VERSION
!define APP_VERSION "1.10.5"
!endif
!define PUBLISHER "Nishant Kumar"
!define EXE_NAME "Pramaan.exe"
!define INSTALL_DIR "$PROGRAMFILES64\Pramaan"

!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"
!include "WordFunc.nsh"

Name "${APP_NAME} ${APP_VERSION}"
OutFile "..\dist\Pramaan-${APP_VERSION}-Setup.exe"
InstallDir "${INSTALL_DIR}"
InstallDirRegKey HKLM "Software\Pramaan" "InstallDir"
RequestExecutionLevel admin
Unicode true

VIProductVersion "${APP_VERSION}.0"
VIAddVersionKey "ProductName" "${APP_NAME}"
VIAddVersionKey "CompanyName" "${PUBLISHER}"
VIAddVersionKey "FileDescription" "${APP_NAME} Installer"
VIAddVersionKey "FileVersion" "${APP_VERSION}"
VIAddVersionKey "LegalCopyright" "Copyright © 2026 ${PUBLISHER}"

; Installer icon (uses the same icon as the application).
!define MUI_ICON "..\build\icon.ico"
!define MUI_UNICON "..\build\icon.ico"

; Pages.
!insertmacro MUI_PAGE_LICENSE "license.txt"
!define MUI_PAGE_CUSTOMFUNCTION_PRE DirectoryPre
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES

!define MUI_FINISHPAGE_RUN "$INSTDIR\${EXE_NAME}"
!define MUI_FINISHPAGE_RUN_TEXT "Launch Pramaan"
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

Var UpgradeMode
Var InstalledVersion

Function .onInit
    StrCpy $UpgradeMode "Install"

    ; Detect Existing Installation
    ReadRegStr $0 HKLM "Software\Pramaan" "InstallDir"
    ${If} $0 != ""
        StrCpy $INSTDIR $0
        
        ReadRegStr $InstalledVersion HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Pramaan" "DisplayVersion"
        ${If} $InstalledVersion == ""
            StrCpy $UpgradeMode "Upgrade"
            MessageBox MB_OK|MB_ICONINFORMATION "Current Version:$\nUnknown$\n$\nInstaller Version:$\n${APP_VERSION}$\n$\nThe installer will upgrade PRAMAAN while preserving user settings and forensic data."
        ${Else}
            ${VersionCompare} $InstalledVersion "${APP_VERSION}" $1
            ${If} $1 == 0
                StrCpy $UpgradeMode "Repair"
                MessageBox MB_OK|MB_ICONINFORMATION "The installed version matches this installer.$\n$\nApplication files will be repaired."
            ${ElseIf} $1 == 1
                StrCpy $UpgradeMode "Downgrade"
                MessageBox MB_YESNO|MB_ICONEXCLAMATION "A newer version is already installed.$\n$\nInstaller:$\n${APP_VERSION}$\n$\nInstalled:$\n$InstalledVersion$\n$\nContinue anyway?" IDYES continue_downgrade
                Abort "Installation cancelled by user."
                continue_downgrade:
            ${ElseIf} $1 == 2
                StrCpy $UpgradeMode "Upgrade"
                MessageBox MB_OK|MB_ICONINFORMATION "Current Version:$\n$InstalledVersion$\n$\nInstaller Version:$\n${APP_VERSION}$\n$\nThe installer will upgrade PRAMAAN while preserving user settings and forensic data."
            ${EndIf}
        ${EndIf}
    ${EndIf}
FunctionEnd

Function DirectoryPre
    ${If} $UpgradeMode != "Install"
        Abort ; Skip directory page to lock installation path during upgrades/repairs
    ${EndIf}
FunctionEnd

Section "Install"
    ; Detect Running Application
    check_running:
        nsExec::ExecToStack 'cmd.exe /C tasklist /FI "IMAGENAME eq ${EXE_NAME}" | find /I "${EXE_NAME}"'
        Pop $0
        Pop $1
        ${If} $0 == "0"
            MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Pramaan is currently running.$\n$\nPlease close Pramaan before continuing with the installation." IDRETRY check_running IDCANCEL cancel_install
            cancel_install:
                Abort "Installation cancelled because Pramaan is currently running."
        ${EndIf}

    ${If} $UpgradeMode == "Upgrade"
    ${OrIf} $UpgradeMode == "Repair"
    ${OrIf} $UpgradeMode == "Downgrade"
        Delete "$INSTDIR\Pramaan.exe"
        Delete "$INSTDIR\Uninstall.exe"
        RMDir /r "$INSTDIR\_internal"
    ${EndIf}

    SetOutPath "$INSTDIR"
    ; Copy the entire PyInstaller one-dir bundle.
    File /r "..\dist\Pramaan\*.*"

    ; Start Menu shortcut.
    CreateDirectory "$SMPROGRAMS\Pramaan"
    CreateShortCut "$SMPROGRAMS\Pramaan\Pramaan.lnk" "$INSTDIR\${EXE_NAME}" \
        "" "$INSTDIR\${EXE_NAME}" 0
    CreateShortCut "$SMPROGRAMS\Pramaan\Uninstall Pramaan.lnk" "$INSTDIR\Uninstall.exe"

    ; Desktop shortcut.
    CreateShortCut "$DESKTOP\Pramaan.lnk" "$INSTDIR\${EXE_NAME}" \
        "" "$INSTDIR\${EXE_NAME}" 0

    ; Uninstaller + Add/Remove Programs registration.
    WriteUninstaller "$INSTDIR\Uninstall.exe"
    WriteRegStr HKLM "Software\Pramaan" "InstallDir" "$INSTDIR"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Pramaan" \
        "DisplayName" "${APP_NAME}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Pramaan" \
        "DisplayVersion" "${APP_VERSION}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Pramaan" \
        "Publisher" "${PUBLISHER}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Pramaan" \
        "UninstallString" '"$INSTDIR\Uninstall.exe"'
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Pramaan" \
        "DisplayIcon" '"$INSTDIR\${EXE_NAME}"'
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Pramaan" \
        "NoModify" 1
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Pramaan" \
        "NoRepair" 1

    ; Estimated Size
    ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
    IntFmt $0 "0x%08X" $0
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Pramaan" \
        "EstimatedSize" "$0"
SectionEnd

Section "Uninstall"
    Delete "$SMPROGRAMS\Pramaan\Pramaan.lnk"
    Delete "$SMPROGRAMS\Pramaan\Uninstall Pramaan.lnk"
    RMDir "$SMPROGRAMS\Pramaan"
    Delete "$DESKTOP\Pramaan.lnk"
    ; Explicitly delete installer-managed files and directories
    Delete "$INSTDIR\Pramaan.exe"
    Delete "$INSTDIR\Uninstall.exe"
    RMDir /r "$INSTDIR\_internal"

    ; Attempt to remove the installation directory safely
    ; This will only succeed if the directory is completely empty
    ; Preserving user evidence, reports, and portable mode data (data/ directory)
    RMDir "$INSTDIR"
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\Pramaan"
    DeleteRegKey HKLM "Software\Pramaan"
SectionEnd
