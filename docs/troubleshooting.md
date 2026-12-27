\# Troubleshooting log



Environment: personal Windows 11 Home PC. Smart App Control is ON and I kept it on deliberately.



\## 1. Python version (20 Dec)

setup.ps1 says Python 3.13 has prebuilt llama-cpp wheels. The launcher installed Python 3.15.3, so I built .venv on Python 3.13.17.



\## 2. setup.ps1 stopped at the AI engine step (21 Dec)

A harmless pip "not installed" warning was treated as an error. I installed llama-cpp-python by hand into .venv. Setup then ran, and 229 offline tests passed and 10 failed (all report export).



\## 3. Smart App Control blocked torch\_python.dll (21 Dec)

Fortis crashed when loading sentence-transformers. I added a torch-free embedding backend that uses llama.cpp with a small GGUF model (core/llama\_embeddings.py, EMBEDDING\_BACKEND=llama-cpp). Commit 1497d67.



\## 4. Smart App Control blocked grpc cygrpc (27 Dec)

chromadb loads grpc only for an optional telemetry exporter. Downgrading grpcio from 1.86.1 to 1.85.5 did not help. I added core/\_compat.py, which registers a stand-in if grpc cannot load. Commit d913aaa.



\## 5. Smart App Control blocked llama.dll and ggml.dll (27 Dec) - open

The Windows Code Integrity log shows "Smart App Control Block Details": python.exe tried to load llama\_cpp\\lib\\ggml.dll, which did not meet the Enterprise signing level. Get-AuthenticodeSignature reports llama.dll as NotSigned. These files loaded on 21-23 Dec. I do not know why they stopped working.

I emailed the module leader. Reply: try a VM, and record the issues as part of the assignment.



\## 6. Moved Fortis to WSL2 Ubuntu (27 Dec)

The module leader advised trying a VM. I installed WSL2 (Ubuntu) and kept Smart App Control on in Windows.

\- torch and llama\_cpp import in Ubuntu with no Application Control block, and torch can use the GPU.

\- setup.sh installed the libraries on Python 3.14.4. The CUDA llama-cpp wheel failed with "No space left on device" even though 944 GB were free; the CPU wheel then worked. Cause unknown.

\- setup.sh stops at the offline tests: the same 10 report-export tests fail on Linux, so this is a repo bug and not a Windows problem.

\- The desktop window cannot open in WSL, so I run headless: python -m server.app --port 8757, then open http://127.0.0.1:8757 in the Windows browser.

\- I copied the model file from Windows into \~/.local/share/Fortis/models to avoid downloading 2.7 GB again.

