# Setup – before the first session

Install this at home and test it once, so the first session does not start with installing. It takes about
30 minutes. Stuck? Ask your teacher.

### 1. Rhino 8

Rhino 8 with Grasshopper, updated to the latest service release (Rhino: Help → Check for Updates). PRC needs 8.19 or
newer.

### 2. PRC, the robot plug-in

PRC (Robots in Architecture) simulates the robot in Grasshopper. It has two parts: the Grasshopper plug-in and a
server that does the robot's computations. The package in Rhino's Package Manager holds only the plug-in, so install
from the PRC portal instead.

1. Open https://portal.robotsinarchitecture.org/download and download the installer for your system.
2. **Windows 10 or 11 (x64):** run the installer. It installs the server and the Grasshopper plug-in.
3. **Mac:** PRC needs Apple silicon (M1 or newer) and macOS 15 or newer. Open the DMG, drag *PRC.Server* into
   Applications and copy the *PRC.GH* folder into Grasshopper's components folder (in Grasshopper: File → Special
   Folders → Components Folder). On its first start the server asks to trust its certificate.
4. **Licence:** PRC needs one. Sign in on the same portal with your email address (a one-time code arrives by mail):
   every user can get a free Community licence there. Your teacher tells you before the first session whether that
   is enough for the course or which licence to use.

The course is tested with PRC 1.825.0. If the portal offers only a newer build, install that one: the test below
shows whether it works.

### 3. The course files

On the repo's GitHub page open **Releases**, pick the version your teacher names, download **Source code (zip)** and
unpack it.

### 4. Test your laptop

1. Open `rhino/DW_Example.3dm` from the unpacked folder. Type `Grasshopper` and open `grasshopper/DW_Master.gh`.
2. Wait until it has computed: up to a minute, longer on the first start of the PRC server.
3. Top left in the viewport the status shows green lines and no red STOP, and **Valid** in 11 STATUS reads `True`.

If a PRC component says it cannot reach its server, start *PRC Server* (Windows: Start menu; Mac: Applications) and
press F5 in Grasshopper. Still not `True`? Send your teacher a screenshot of the viewport and of 11 STATUS before the
first session. The course is tested on Windows: on a Mac, run this test early, and if it fails, team up with someone
on Windows.

### 5. GitHub, one person per team

In the second session each team uploads its file to the repo. One person per team makes a free account on
github.com and sends the user name to the teacher, who adds it to the repo. The repo is public and shows that user
name: pick one without your full name if you prefer.
