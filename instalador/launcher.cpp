#include <windows.h>
#include <string>
#include <vector>
int WINAPI wWinMain(HINSTANCE, HINSTANCE, PWSTR args, int) {
    wchar_t buffer[32768];
    DWORD n=GetModuleFileNameW(nullptr,buffer,32768);
    if(!n || n>=32768) return 1;
    std::wstring caminho(buffer,n);
    std::wstring base=caminho.substr(0,caminho.find_last_of(L"\\/"));
    std::wstring python=base+L"\\python\\pythonw.exe";
    std::wstring comando=L"\""+python+L"\" -I -B \""+base+L"\\iniciar_instalado.py\"";
    if(args && *args) comando+=L" "+std::wstring(args);
    std::vector<wchar_t> linha(comando.begin(),comando.end());linha.push_back(0);
    STARTUPINFOW si{};si.cb=sizeof(si);PROCESS_INFORMATION pi{};
    if(!CreateProcessW(python.c_str(),linha.data(),nullptr,nullptr,FALSE,CREATE_NO_WINDOW,nullptr,base.c_str(),&si,&pi)) {
        MessageBoxW(nullptr,L"Não foi possível iniciar o Robô Sisbajud. Reinstale o aplicativo.",L"Robô Sisbajud",MB_OK|MB_ICONERROR);return 1;
    }
    CloseHandle(pi.hThread);WaitForSingleObject(pi.hProcess,INFINITE);
    DWORD resultado=1;GetExitCodeProcess(pi.hProcess,&resultado);CloseHandle(pi.hProcess);return static_cast<int>(resultado);
}
