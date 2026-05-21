# ⚡ BRAINDANCE.

A brutalist, monospaced remote control, system management, and telemetry console designed for Windows hosts. Braindance allows you to monitor hardware status, execute system macros, manage files, control audio/media, and execute remote terminal commands from any client device (like a smartphone or tablet) within your local area network (LAN).

---

## 📂 Project Architecture

The application is structured into a lightweight Python/Flask backend and a clean, single-page HTML/JS/CSS frontend:

- **Backend** (`python run.py`): Starts a Flask server on port `5050` to handle system commands, file uploads/downloads, telemetry, and input injection.
- **Frontend** (`python -m http.server 8000` inside `frontend` directory): Serves the brutalist static user interface on port `8000`.
- **Automatic Launcher** ([launch.vbs](./launch.vbs)): Spawns both servers silently in the background and opens the web console.

---

## ✨ Features

- 📊 **Deep System Telemetry**: Live tracker for CPU load, RAM usage, dual GPU stats, disk capacities, network throughput, battery status, and top 20 active processes.
- ⚙️ **System Macros**: Lock workstation, purge standby/working RAM, close active game launchers (Steam, Discord, etc.), trigger system sleep, toggle display power, reboot, or perform a forced shutdown.
- 📸 **Live Screenshot Capture**: Grab high-quality screen captures from the host and download them directly to your client device.
- 🖱️ **Remote Input Injector**: Virtual touchpad for pointer movement, click triggers, and remote keyboard inputs (text payloads or custom key combinations like Alt+Tab).
- 🐚 **Remote Terminal (Command Exec)**: A secure green-screen remote terminal to execute commands directly on the host machine.
- 📂 **File Browser & Wi-Fi Airdrop**: Download files, browse directories, search media, and drop files directly onto the host PC.
- 🛡️ **Double-Ring Security**: Implements Network Layer Security (IP Whitelisting) and Application Layer Security (Biometric/Header Token authentication).

---

## 🛠️ Prerequisites

- **Host OS**: Windows 10 or 11 (many endpoints utilize Windows API assemblies: `winsound`, `winreg`, `ctypes`, and `comtypes`).
- **Python**: version 3.8 or higher.
  > [!IMPORTANT]
  > Ensure you check **"Add Python to PATH"** during your Python installation.

---

## 🚀 Step-by-Step setup guide

Follow these steps from opening your terminal to deploying the final connection on your mobile device.

### Step 1: Open Terminal and Navigate to Project
Open **Command Prompt (CMD)** or **PowerShell** on your host PC and navigate to your project directory:
```cmd
cd /d C:\path\to\braindance
```
*(Replace `C:\path\to\braindance` with the actual path where you cloned/extracted the project folder on your PC).*

---

### Step 2: Set Up a Python Virtual Environment
A virtual environment isolates packages to prevent dependency conflicts with other projects:

1. **Create the environment**:
   ```cmd
   python -m venv .venv
   ```
2. **Activate the environment**:
   - **Windows Command Prompt (CMD)**:
     ```cmd
     .venv\Scripts\activate
     ```
   - **Windows PowerShell**:
     ```powershell
     .venv\Scripts\activate.ps1
     ```
     *(If PowerShell blocks script execution, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process` first)*

---

### Step 3: Install Required Dependencies
With the virtual environment active, run the following command to install all backend dependencies:
```cmd
pip install -r requirements.txt
```
This installs the following packages:
- `Flask` & `flask-cors` (Server Framework)
- `psutil` (System Monitoring)
- `Pillow` (Screenshot Capturing)
- `plyer` (Windows Toast Notifications)
- `pycaw` & `comtypes` (Master Volume Audio Utilities)

---

### Step 4: Configure Settings File
1. Copy the template configuration file to create your active configuration:
   ```cmd
   copy braindance_config.json.example braindance_config.json
   ```
2. Open [braindance_config.json](./braindance_config.json) in your editor. It contains the following properties:
   - `"auth_token"`: A unique secret token (e.g. `YOUR_SECRET_SECURE_TOKEN_HERE`). This token must match what you enter in your client browser settings to authorize commands.
   - `"allowed_ips"`: A whitelist array containing IPs allowed to run commands (e.g. `["127.0.0.1", "192.168.1.100"]`).
   - `"firewall_enabled"`: Set to `false` for initial testing. Set to `true` to enforce IP whitelisting.
   - `"remote_shell_enabled"`: Set to `true` if you want to allow executing host commands from the console terminal tab.

---

### Step 5: Start the Servers

Choose one of the two methods below to start the backend and frontend:

#### Method A: The Quick Launcher (Run in Background)
Simply double-click [launch.vbs](./launch.vbs) in Windows Explorer, or execute it from the command line:
```cmd
wscript launch.vbs
```
This script dynamically detects its directory, finds the active virtual environment (`.venv`), and silently provisions:
- The backend API server on `http://localhost:5050`
- The frontend HTTP server on `http://localhost:8000`
- Opens your default web browser directly to `http://localhost:8000`

#### Method B: Manual Startup (For Logging & Debugging)
To see console print logs, start both services in separate command windows:

1. **Terminal 1 (Backend API)**:
   ```cmd
   .venv\Scripts\activate
   python run.py
   ```
2. **Terminal 2 (Frontend Static Server)**:
   ```cmd
   cd frontend
   python -m http.server 8000
   ```
3. Open your browser and navigate to `http://localhost:8000`.

---

### Step 6: Connect from a Client Device (The Finals)

To control your PC from a client device (e.g., your smartphone or tablet) over your local Wi-Fi:

1. **Find your PC's Local IP Address**:
   In your host terminal, run:
   ```cmd
   ipconfig
   ```
   Locate your active network adapter (e.g., *Wireless LAN adapter Wi-Fi*) and write down the **IPv4 Address** (e.g., `192.168.1.100`).
2. **Open the Console on your Mobile Device**:
   Ensure your phone is connected to the **same Wi-Fi network** as your PC. Open your phone's browser and go to:
   ```text
   http://<YOUR_PC_IP>:8000
   ```
   *(Replace `<YOUR_PC_IP>` with the address you found in the step above, e.g., `http://192.168.1.100:8000`)*
3. **Authenticate in the Interface**:
   - In the top-right corner of the mobile interface, tap **[SETTINGS]**.
   - Enter your **Secret Authorization Token** exactly as defined in your [braindance_config.json](./braindance_config.json) file.
   - Click **[SAVE]**.
4. **Complete Connection**:
   You can now view live telemetry, run macros, move the mouse cursor, and send keyboard commands!

---

## ⏰ Setup Automatic Startup on Windows Boot

If you want the Braindance console and servers to start automatically in the background whenever you log into Windows:

1. Press `Win + R` to open the Windows **Run** dialog box.
2. Type `shell:startup` and press **Enter**. This opens your Windows user **Startup** folder in File Explorer.
3. Right-click inside the folder and select **New > Shortcut**.
4. In the location text box, enter the full path to your `launch.vbs` script (or click **Browse...** to find it, e.g., `C:\path\to\braindance\launch.vbs`).
5. Click **Next**, name the shortcut `Braindance`, and click **Finish**.

*Now, every time you log into your Windows account, Braindance will initialize automatically in the background.*

---

## 🔒 Security & Lockdown Guidance

> [!WARNING]
> Because Braindance can execute shell commands, lock the PC, and browse filesystem directories, you must secure it properly:

1. **Static IP Assignment**:
   Your router may rotate your phone's IP address dynamically via DHCP. If you enable the firewall (`firewall_enabled: true`) and your phone's IP changes, you will get a `403 Forbidden` error. We recommend configuring a **Static IP Reservation** for your control devices in your router settings.
2. **Disable Remote Terminal if Untrusted**:
   If you do not plan to execute CMD terminal statements, keep `"remote_shell_enabled"` set to `false` in [braindance_config.json](./braindance_config.json) to eliminate shell command vulnerabilities.

---

## 📖 Additional Documentation References
- [API Routes Reference](./docs/API_ROUTES.md) - Complete endpoints mapping.
- [UI Components Reference](./docs/UI_COMPONENTS.md) - Design system guidelines.
- [Feature Expansion Board](./docs/FEATURE_IDEAS.md) - Proposed milestones.
