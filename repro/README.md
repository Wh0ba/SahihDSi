# Optional pinned build toolchain (Linux x86_64)

This uses the same original 15-package pinned BlocksDS / Wonderful toolchain
recipe from the author's prior RetroLink source archive. Every SHA-256 is
checked against the pinned values before extraction. No SDK binaries are
distributed here. This is only needed if rebuilding the source.

Install the system patchelf, or install the pinned Python package into a
local project directory:

    python3 -m pip install --target patch-bin patchelf==0.19.3

From this directory run:

    python3 bootstrap.py

Then set, from this directory:

    export WONDERFUL_TOOLCHAIN="$PWD/root/opt/wonderful"
    export BLOCKSDS="$WONDERFUL_TOOLCHAIN/thirdparty/blocksds/core"
    export BLOCKSDSEXT="$WONDERFUL_TOOLCHAIN/thirdparty/blocksds/external"
    export PATH="$WONDERFUL_TOOLCHAIN/toolchain/gcc-arm-none-eabi/bin:$PATH"

Build the native project according to its README. If reader bitmap assets
change, force a rebuild with make -B since NitroFS file-content changes may not
refresh the directory timestamp tracked by the default SDK Makefile.
