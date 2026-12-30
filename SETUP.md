# Setup – before the first session

Install this at home and test it once, so the first session does not start with installing. It takes about
30 minutes. Stuck? Ask your teacher.

### 1. Rhino 8

You need **Rhino 8** with Grasshopper, not Rhino 9: there the robot plug-in runs in Grasshopper 2 only, and the
course files are made for Grasshopper 1. Both versions can be installed side by side.

- Rhino 8 is at the bottom of https://www.rhino3d.com/download, under *Archive*.
- A licence in your Rhino account or a team licence of your school works in Rhino 8 as well. For a single-computer
  licence of Rhino 9, get a key at https://www.rhino3d.com/access-rhino-8. The free trial is Rhino 9 only: if you
  have no licence, ask your teacher.
- Update it to the latest service release (Help → Check for Updates). PRC needs 8.19 or newer.

### 2. PRC, the robot plug-in

PRC (Robots in Architecture) simulates the robot in Grasshopper. It has two parts: the Grasshopper plug-in and a
server that does the robot's computations. The package in Rhino's Package Manager holds only the plug-in, so install
from the PRC portal instead.

1. Close Rhino. Open https://portal.robotsinarchitecture.org/download and download the installer for your system.
2. **Windows 10 or 11 (x64):** run the installer. It installs the server and the Grasshopper plug-in. Say yes when it
   asks to install a certificate: without it the plug-in cannot talk to the server.
3. **Mac:** PRC needs Apple silicon (M1 or newer) and macOS 15 or newer. Open the DMG, drag *PRC.Server* into
   Applications and copy the *PRC.GH* folder into Grasshopper's components folder (in Grasshopper: File → Special
   Folders → Components Folder). On its first start the server asks to trust its certificate.
4. **Licence:** start *Parametric Robot Control* (Windows: Start menu; Mac: *PRC.Server* in Applications). In its
   window click the shield with the red mark, scroll down and press **Sign-in / Prepare Activation**. Sign in with
   your email address (a six-digit code arrives by mail), then press **Request Activation**. Everyone gets a free
   Community licence this way. Your teacher tells you before the first session whether the course needs another one.

Leave that window open while you work: closing it stops the server. The course uses PRC 1.825. If the
portal offers only a newer build, install that one: the test below shows whether it works.

### 3. The course files

On the repo's GitHub page open **Releases**, pick the version your teacher names, download **Source code (zip)** and
unpack it (Windows: right-click the zip → Extract All). Always work in the unpacked folder: files opened inside the
zip do not find each other.

### 4. Test your laptop

1. In Rhino open `rhino/DW_Example.3dm` from the unpacked folder. Type `Grasshopper`, close its welcome window
   (*Getting started with Grasshopper*), and in the Grasshopper window open `grasshopper/DW_Master.gh` (File → Open
   Document).
2. Wait until it has computed: up to a minute, longer on the first start of the PRC server.
3. Look at the top left of the Rhino viewport. Two green lines and no red STOP line: your laptop is ready. On the
   Grasshopper canvas, **Valid** in the box 11 STATUS then reads `True`.

An orange or a red line, or no lines at all?

- The orange line `PRC has not simulated this program yet` stays, or no lines show: PRC cannot reach its server.
  Start *Parametric Robot Control* again and press F5 in Grasshopper (Mac: Fn+F5).
- PRC components are missing: type `SetDotNetRuntime` in Rhino, choose `NETCore` and restart Rhino.
- Still not? Send your teacher a screenshot of the viewport and of the box 11 STATUS before the first session. To find
  a box on the canvas, scroll to zoom and drag with the right mouse button.

The course is tested on Windows. On a Mac run this test early, and if it fails, team up with someone on Windows.

### 5. GitHub, one person per team

In the second session each team uploads its file to the repo. One person per team makes a free account on
github.com and sends the user name to the teacher, who has it added to the repo. GitHub then sends an invitation by
mail: accept it within a week, the upload does not work without it. The repo is public and shows that user name: pick
one without your full name if you prefer.
