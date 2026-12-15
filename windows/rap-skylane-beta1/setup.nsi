Target amd64-unicode
Unicode true
!include "MUI2.nsh"
Name "RAP Skylane Beta 1"
OutFile "RAP-Skylane-Beta1-Windows-x64.exe"
RequestExecutionLevel user
ManifestDPIAware true
SetCompressor /SOLID lzma
SetCompressorDictSize 16
InstallDir "$DESKTOP\X-Plane 12"
BrandingText "RAP Skylane    /    182T + T182T    /    Windows x64"
VIProductVersion "1.0.0.1"
VIAddVersionKey "ProductName" "RAP Skylane"
VIAddVersionKey "FileDescription" "RAP Skylane Beta 1 for X-Plane 12"
VIAddVersionKey "FileVersion" "1.0.0 Beta 1"
VIAddVersionKey "LegalCopyright" "RAP Skylane contributors"
!define MUI_WELCOMEPAGE_TITLE "RAP Skylane Beta 1"
!define MUI_WELCOMEPAGE_TEXT "Install the CAP 182T and turbo T182T for X-Plane 12 on Windows.$\r$\n$\r$\nClose X-Plane before continuing. Setup uses your stock C172 SP G1000 and requires 2 GB of free space. Both aircraft are built offline and checked before installation.$\r$\n$\r$\nExisting aircraft are left in place. Live direction finding requires CAP-VSAR separately."
!insertmacro MUI_PAGE_WELCOME
!define MUI_DIRECTORYPAGE_TEXT_TOP "Select the X-Plane 12 folder containing Aircraft and Airfoils. Setup adds both Skylanes under Aircraft\CAP."
!define MUI_DIRECTORYPAGE_TEXT_DESTINATION "X-Plane 12 folder"
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE CheckFolder
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "Both Skylanes are installed"
!define MUI_FINISHPAGE_TEXT "Start X-Plane 12 and search for RAP in Flight Configuration.$\r$\n$\r$\nChoose the 182T or the T182T Turbo Skylane. Both are marked CAP Beta 1.$\r$\n$\r$\nFor removal and operating notes, open RAP-Readme.txt in either aircraft folder."
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "English"
Function CheckFolder
 IfFileExists "$INSTDIR\Aircraft\Laminar Research\Cessna 172 SP\Cessna_172SP_G1000.acf" 0 bad
 IfFileExists "$INSTDIR\Airfoils\NACA 2412 (popular).afl" good bad
 bad:
 MessageBox MB_ICONEXCLAMATION|MB_OK "Choose the X-Plane 12 folder with the stock C172 SP G1000 and NACA 2412 airfoil."
 Abort
 good:
FunctionEnd
Section
 InitPluginsDir
 SetOutPath "$PLUGINSDIR"
 SetDetailsPrint none
 File /r "pkg\*"
 SetDetailsPrint both
 DetailPrint "Building and checking both Skylanes. This may take a few minutes."
 StrCpy $2 "$TEMP\RAP-Skylane-Beta1.log"
 StrCpy $0 -1
 ExecWait '"$PLUGINSDIR\runtime\pythonw.exe" -B -X utf8 "$PLUGINSDIR\setup.py" "$INSTDIR\." "$2"' $0
 StrCmp $0 0 done
 StrCpy $1 "Setup could not complete."
 IfFileExists "$PLUGINSDIR\error.txt" 0 show
 FileOpen $3 "$PLUGINSDIR\error.txt" r
 FileReadUTF16LE $3 $1
 FileClose $3
 show:
 DetailPrint "$1"
 SetErrorLevel 1
 MessageBox MB_OK|MB_ICONSTOP "$1$\r$\n$\r$\nLog file $2" /SD IDOK
 Abort
 done:
 DetailPrint "Installed and checked the 182T and T182T."
SectionEnd
