; Builds the installer: makensis -DEXE=<the program> -DOUT=<the installer> game.nsi
; It installs for the current user only, so Windows does not ask for an administrator.
Unicode true
SetCompressor /SOLID lzma
!include MUI2.nsh
!include FileFunc.nsh
!include LogicLib.nsh

!define NAME "The Long Way Round"
!define VERSION "2.4.0"
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\TheLongWayRound"

Name "${NAME}"
OutFile "${OUT}"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\${NAME}"
InstallDirRegKey HKCU "Software\TheLongWayRound" "Folder"
ManifestDPIAware true
BrandingText "${NAME} ${VERSION}"
VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "${NAME}"
VIAddVersionKey "FileDescription" "${NAME} Setup"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "Made for private use"

!define MUI_ICON "..\..\crates\app\assets\brand\game.ico"
!define MUI_UNICON "..\..\crates\app\assets\brand\game.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "side.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "side.bmp"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "head.bmp"
!define MUI_HEADERIMAGE_UNBITMAP "head.bmp"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "Welcome to ${NAME}"
!define MUI_WELCOMEPAGE_TEXT "Everybody is going somewhere. Get them there.$\r$\n$\r$\nThis will install the game on your computer. If an earlier version is installed, it is replaced and your cities are kept.$\r$\n$\r$\nClose the game before you go on."
!define MUI_FINISHPAGE_RUN "$INSTDIR\${NAME}.exe"
!define MUI_FINISHPAGE_RUN_PARAMETERS "--launcher"
!define MUI_FINISHPAGE_RUN_TEXT "Play now"
!define MUI_FINISHPAGE_SHOWREADME "$INSTDIR\Manual.pdf"
!define MUI_FINISHPAGE_SHOWREADME_TEXT "Read the manual"
!define MUI_FINISHPAGE_SHOWREADME_NOTCHECKED

!insertmacro MUI_PAGE_WELCOME
!define MUI_PAGE_HEADER_TEXT "Terms of use"
!define MUI_PAGE_HEADER_SUBTEXT "Short, and in plain words."
!define MUI_LICENSEPAGE_TEXT_TOP " "
!define MUI_LICENSEPAGE_TEXT_BOTTOM "Choose I Agree to go on."
!insertmacro MUI_PAGE_LICENSE "..\Terms of use.txt"
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; The program file cannot be replaced or removed while the game runs.
!macro CLOSED
  ${If} ${FileExists} "$INSTDIR\${NAME}.exe"
    ; Windows may hold the file for a moment after the game has closed, so a few tries go by before anything is said.
    StrCpy $1 0
    again:
    ClearErrors
    FileOpen $0 "$INSTDIR\${NAME}.exe" a
    ${If} ${Errors}
      ${If} $1 < 10
        IntOp $1 $1 + 1
        Sleep 300
        Goto again
      ${EndIf}
      MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "${NAME} is still running. Close it, then choose Retry." /SD IDCANCEL IDRETRY again
      Abort
    ${EndIf}
    FileClose $0
  ${EndIf}
!macroend

Section "The game" Game
  SectionIn RO
  !insertmacro CLOSED
  SetOutPath "$INSTDIR"
  File "/oname=${NAME}.exe" "${EXE}"
  File "..\Manual.pdf"
  File "..\Terms of use.txt"
  File "..\Third-party licences.txt"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\${NAME}"
  CreateShortcut "$SMPROGRAMS\${NAME}\${NAME}.lnk" "$INSTDIR\${NAME}.exe"
  CreateShortcut "$SMPROGRAMS\${NAME}\Launcher and settings.lnk" "$INSTDIR\${NAME}.exe" "--launcher"
  CreateShortcut "$SMPROGRAMS\${NAME}\Safe mode.lnk" "$INSTDIR\${NAME}.exe" "--safe"
  CreateShortcut "$SMPROGRAMS\${NAME}\Manual.lnk" "$INSTDIR\Manual.pdf"
  CreateShortcut "$SMPROGRAMS\${NAME}\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\TheLongWayRound" "Folder" "$INSTDIR"
  WriteRegStr HKCU "${UNKEY}" "DisplayName" "${NAME}"
  WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNKEY}" "DisplayIcon" "$INSTDIR\${NAME}.exe"
  WriteRegStr HKCU "${UNKEY}" "Publisher" "${NAME}"
  WriteRegStr HKCU "${UNKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UNKEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1
SectionEnd

Section "Soundtrack" Music
  SetOutPath "$INSTDIR\Soundtrack"
  File "..\Soundtrack\*.ogg"
SectionEnd

Section "Shortcut on the desktop" Desk
  SetOutPath "$INSTDIR"
  CreateShortcut "$DESKTOP\${NAME}.lnk" "$INSTDIR\${NAME}.exe"
SectionEnd

Section "Link to city files" Files
  WriteRegStr HKCU "Software\Classes\.lwr" "" "TheLongWayRound.City"
  WriteRegStr HKCU "Software\Classes\TheLongWayRound.City" "" "Saved city"
  WriteRegStr HKCU "Software\Classes\TheLongWayRound.City\DefaultIcon" "" "$INSTDIR\${NAME}.exe,0"
  WriteRegStr HKCU "Software\Classes\TheLongWayRound.City\shell\open\command" "" '"$INSTDIR\${NAME}.exe" "%1"'
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd

Section "-size"
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD HKCU "${UNKEY}" "EstimatedSize" "$0"
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${Game} "The game, its manual and Start menu shortcuts."
  !insertmacro MUI_DESCRIPTION_TEXT ${Music} "Six original pieces. You can use your own music as well."
  !insertmacro MUI_DESCRIPTION_TEXT ${Desk} "Starts the game from the desktop."
  !insertmacro MUI_DESCRIPTION_TEXT ${Files} "Double-clicking a saved city opens it in the game."
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Section "Uninstall"
  !insertmacro CLOSED
  ; Only what was installed is removed, never the whole folder unseen.
  Delete "$INSTDIR\${NAME}.exe"
  Delete "$INSTDIR\Manual.pdf"
  Delete "$INSTDIR\Terms of use.txt"
  Delete "$INSTDIR\Third-party licences.txt"
  Delete "$INSTDIR\Soundtrack\01 - The Long Way Round.ogg"
  Delete "$INSTDIR\Soundtrack\02 - Before the Rush.ogg"
  Delete "$INSTDIR\Soundtrack\03 - Minibus to Westbank.ogg"
  Delete "$INSTDIR\Soundtrack\04 - Green Wave.ogg"
  Delete "$INSTDIR\Soundtrack\05 - Rain on the Flyover.ogg"
  Delete "$INSTDIR\Soundtrack\06 - Everybody Home.ogg"
  RMDir "$INSTDIR\Soundtrack"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$DESKTOP\${NAME}.lnk"
  Delete "$SMPROGRAMS\${NAME}\*.lnk"
  RMDir "$SMPROGRAMS\${NAME}"
  DeleteRegKey HKCU "${UNKEY}"
  DeleteRegKey HKCU "Software\TheLongWayRound"
  DeleteRegKey HKCU "Software\Classes\TheLongWayRound.City"
  ReadRegStr $0 HKCU "Software\Classes\.lwr" ""
  ${If} $0 == "TheLongWayRound.City"
    DeleteRegKey HKCU "Software\Classes\.lwr"
  ${EndIf}
  ${If} ${FileExists} "$APPDATA\${NAME}\*.*"
    MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "Do you want to delete your saved cities, pictures and settings as well?$\r$\n$\r$\nChoose No to keep them for next time." /SD IDNO IDNO keep
    RMDir /r "$APPDATA\${NAME}"
    keep:
  ${EndIf}
SectionEnd
