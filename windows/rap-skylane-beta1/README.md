# RAP Skylane Beta 1 for Windows x64

[Download the installer and SHA-256 checksum](https://github.com/rpcraighead/cap-vsar/releases/tag/rap-skylane-v1.0.0-beta.1-win.1)

Close X-Plane and run the installer. Select the X-Plane 12 folder containing Aircraft and Airfoils. The installer builds both CAP Skylanes offline using the stock C172 SP G1000, Windows XLua and NACA 2412 files from the X-Plane 12.4.4 revision. Allow 2 GB of free space. No separate Python or payware aircraft is needed.

Search for RAP in Flight Configuration. Live DF needs a separate CAP-VSAR provider and an active exercise. For removal or reinstallation, close X-Plane and move both RAP 182T Beta 1 and RAP T182T Beta 1 outside Aircraft/CAP and the Aircraft tree. Existing destination folders are protected. Setup logs to `%TEMP%\RAP-Skylane-Beta1.log`.

The installer is unsigned. The wizard and both builds passed under Wine, including rejection of invalid paths and duplicate installs. Native Windows simulator testing remains pending. See the [Linux flight test results and limitations](../../docs/C182T_RAP_BETA1.md). Keep generated aircraft local.

## Rebuild on Linux

Install Python 3, unzip, MinGW-w64 with the POSIX C++ compiler, NSIS 3.10 with amd64-unicode support, fonts-dejavu-core and the X-Plane SDK 4.x. Put these three archives in one directory. The build checks their hashes before extraction.

- Save the Python 3.13.17 Windows 64-bit embeddable distribution as `py.zip`.
- Save the Pillow 11.3.0 wheel for cp313-cp313-win_amd64 as `pillow.zip`.
- Keep the original filename of the [Windows x64 dual GMA preview ZIP](https://github.com/rpcraighead/RAP-XP12-CT206H/releases/tag/v1.0.0-rc.1-gma.1).

From the repository root run `SDK=/path/to/SDK bash windows/rap-skylane-beta1/build.sh /path/to/archives`. The script prints the temporary output directory. It fetches the pinned FlightGear source if absent, stages the Windows scripts and dependencies, compiles the cabin plugin and builds the executable. Build timestamps and linker output can change the checksum. Verify downloads against the checksum attached to the same release.
