#include <flutter/dart_project.h>
#include <flutter/flutter_view_controller.h>
#include <windows.h>

#include <string>

#include "flutter_window.h"
#include "rust_api.h"
#include "utils.h"

HWND FindRunningWindow() {
  const auto find_running_window =
      RustApiFunction<HWND (*)()>("wren_find_running_window");
  return find_running_window == nullptr ? nullptr : find_running_window();
}

void ForwardLinks(HWND window) {
  if (const auto forward_links =
          RustApiFunction<void (*)(HWND)>("wren_forward_links")) {
    forward_links(window);
  }
}

void ActivateWindow(HWND window) {
  if (const auto activate_window =
          RustApiFunction<void (*)(HWND)>("wren_activate_window")) {
    activate_window(window);
  }
}

// Portable build: temporary files of this process and of the Core it starts
// land in userdata\tmp beside the executable instead of %TEMP%.
void UsePortableTemp() {
  std::wstring path(MAX_PATH, L'\0');
  DWORD length = 0;
  for (;;) {
    length = ::GetModuleFileNameW(nullptr, path.data(),
                                  static_cast<DWORD>(path.size()));
    if (length == 0) {
      return;
    }
    if (length < path.size()) {
      break;
    }
    path.resize(path.size() * 2);
  }
  path.resize(length);
  const size_t separator = path.find_last_of(L"\\/");
  if (separator == std::wstring::npos) {
    return;
  }
  const std::wstring data = path.substr(0, separator) + L"\\userdata";
  const std::wstring temp = data + L"\\tmp";
  ::CreateDirectoryW(data.c_str(), nullptr);
  ::CreateDirectoryW(temp.c_str(), nullptr);
  if (::GetFileAttributesW(temp.c_str()) == INVALID_FILE_ATTRIBUTES) {
    return;
  }
  ::SetEnvironmentVariableW(L"TEMP", temp.c_str());
  ::SetEnvironmentVariableW(L"TMP", temp.c_str());
}

int APIENTRY wWinMain(_In_ HINSTANCE instance, _In_opt_ HINSTANCE prev,
                      _In_ wchar_t *command_line, _In_ int show_command) {
  if (HWND running = FindRunningWindow()) {
    ForwardLinks(running);
    ActivateWindow(running);
    return EXIT_SUCCESS;
  }

  UsePortableTemp();

  // Attach to console when present (e.g., 'flutter run') or create a
  // new console when running with a debugger.
  if (!::AttachConsole(ATTACH_PARENT_PROCESS) && ::IsDebuggerPresent()) {
    CreateAndAttachConsole();
  }

  // Initialize COM, so that it is available for use in the library and/or
  // plugins.
  ::CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);

  flutter::DartProject project(L"data");

  std::vector<std::string> command_line_arguments =
      GetCommandLineArguments();

  project.set_dart_entrypoint_arguments(std::move(command_line_arguments));

  FlutterWindow window(project);
  Win32Window::Point origin(10, 10);
  Win32Window::Size size(1280, 720);
  if (!window.Create(L"Wren", origin, size)) {
    return EXIT_FAILURE;
  }
  window.SetQuitOnClose(true);

  ::MSG msg;
  while (::GetMessage(&msg, nullptr, 0, 0)) {
    ::TranslateMessage(&msg);
    ::DispatchMessage(&msg);
  }

  ::CoUninitialize();
  return EXIT_SUCCESS;
}
