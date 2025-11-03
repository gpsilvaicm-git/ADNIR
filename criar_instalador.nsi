; Script NSIS para criar instalador do Extrator SIAPE
; Requer NSIS (Nullsoft Scriptable Install System) instalado

!define APPNAME "Extrator SIAPE"
!define COMPANYNAME "ADNIR"
!define DESCRIPTION "Extrator de Consignacoes SIAPE para CSV"
!define VERSIONMAJOR 1
!define VERSIONMINOR 0
!define VERSIONBUILD 0
!define HELPURL "http://..." ; "Support Information" link
!define UPDATEURL "http://..." ; "Product Updates" link
!define ABOUTURL "http://..." ; "Publisher" link

; Inclui verificacao de versao do Windows
!include "MUI2.nsh"

; Configuracao basica
Name "${APPNAME}"
OutFile "ExtratorSIAPE_Instalador.exe"
InstallDir "$PROGRAMFILES\${COMPANYNAME}\${APPNAME}"
RequestExecutionLevel admin ; Requer direitos de administrador

; Interface
!define MUI_ICON "app.ico" ; Adicione um icone se tiver
!define MUI_UNICON "app.ico" ; Adicione um icone se tiver

; Paginas do instalador
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

; Paginas do desinstalador
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH

; Idiomas
!insertmacro MUI_LANGUAGE "PortugueseBR"

; Secao de instalacao
Section "Install"
    SetOutPath "$INSTDIR"
    
    ; Copia os arquivos
    File "dist\ExtratorSIAPE.exe"
    File "dist\LEIA-ME.txt"
    
    ; Cria atalho no menu Iniciar
    CreateDirectory "$SMPROGRAMS\${COMPANYNAME}\${APPNAME}"
    CreateShortCut "$SMPROGRAMS\${COMPANYNAME}\${APPNAME}\${APPNAME}.lnk" "$INSTDIR\ExtratorSIAPE.exe"
    CreateShortCut "$SMPROGRAMS\${COMPANYNAME}\${APPNAME}\Leia-me.lnk" "$INSTDIR\LEIA-ME.txt"
    
    ; Cria atalho na area de trabalho
    CreateShortCut "$DESKTOP\${APPNAME}.lnk" "$INSTDIR\ExtratorSIAPE.exe"
    
    ; Registra no Painel de Controle
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "DisplayName" "${APPNAME}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "Publisher" "${COMPANYNAME}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "HelpLink" "${HELPURL}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "URLUpdateInfo" "${UPDATEURL}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "URLInfoAbout" "${ABOUTURL}"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "DisplayVersion" "${VERSIONMAJOR}.${VERSIONMINOR}.${VERSIONBUILD}"
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "VersionMajor" ${VERSIONMAJOR}
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "VersionMinor" ${VERSIONMINOR}
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "NoModify" 1
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}" "NoRepair" 1
    WriteUninstaller "$INSTDIR\Uninstall.exe"
SectionEnd

; Secao de desinstalacao
Section "Uninstall"
    ; Remove arquivos
    Delete "$INSTDIR\ExtratorSIAPE.exe"
    Delete "$INSTDIR\LEIA-ME.txt"
    Delete "$INSTDIR\Uninstall.exe"
    
    ; Remove atalhos
    Delete "$SMPROGRAMS\${COMPANYNAME}\${APPNAME}\${APPNAME}.lnk"
    Delete "$SMPROGRAMS\${COMPANYNAME}\${APPNAME}\Leia-me.lnk"
    Delete "$DESKTOP\${APPNAME}.lnk"
    RMDir "$SMPROGRAMS\${COMPANYNAME}\${APPNAME}"
    RMDir "$SMPROGRAMS\${COMPANYNAME}"
    RMDir "$INSTDIR"
    
    ; Remove registro
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APPNAME}"
SectionEnd

