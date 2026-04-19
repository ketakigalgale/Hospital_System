# 🏥 Hospital Bed Allocation System
### Data Structures Lab Project — Group 3

> **Two Data Structures:**
> - **Min-Heap (Priority Queue)** → Patient waiting queue
> - **Singly Linked List** → Bed management
>
> **Backend:** C | **GUI:** Python Streamlit

---

## 📁 Project Structure

```
hospital_system/
├── hospital_core.c       ← C program (Min-Heap + Linked List)
├── hospital_bridge.py    ← Python ↔ C communication layer
├── app.py                ← Streamlit GUI
├── requirements.txt      ← Python dependencies
├── run_windows.bat       ← One-click setup for Windows
├── run_linux_mac.sh      ← One-click setup for Linux/Mac
└── README.md
```

---

## ⚙️ Setup — Step by Step

### Prerequisites

| Tool | Purpose | Download |
|------|---------|----------|
| GCC  | Compile C code | Windows: [MinGW/WinLibs](https://winlibs.com/) / Linux: `sudo apt install gcc` / Mac: `brew install gcc` |
| Python 3.9+ | Run Streamlit | [python.org](https://python.org) |
| pip  | Install packages | Included with Python |

---

### 🪟 Windows Setup

**Option A — One Click:**
```
Double-click run_windows.bat
```

**Option B — Manual:**
```cmd
:: Step 1: Open Command Prompt in the project folder

:: Step 2: Compile the C backend
gcc hospital_core.c -o hospital_core.exe -Wall -O2

:: Step 3: Install Python packages
pip install -r requirements.txt

:: Step 4: Run the app
streamlit run app.py
```

---

### 🐧 Linux / Mac Setup

**Option A — One Click:**
```bash
chmod +x run_linux_mac.sh
./run_linux_mac.sh
```

**Option B — Manual:**
```bash
# Step 1: Compile
gcc hospital_core.c -o hospital_core -Wall -O2

# Step 2: Install packages
pip install -r requirements.txt

# Step 3: Run
streamlit run app.py
```

---

### 🌐 Open the App

After running, open your browser at:
```
http://localhost:8501
```

---

## 🎮 How to Use

### First Time — Load Sample Data
1. In sidebar, select **"🌱 Load Sample Data"**
2. Click **"Load Sample Data"** button
3. You'll get 12 beds + 8 patients ready to use

### Add a Patient
1. Select **"➕ Add Patient to Queue"**
2. Enter ID, Name, select Priority and Ward
3. Click **"Add to Queue"**

### Smart Auto-Allocation
1. Select **"⚡ Auto-Allocate (Smart)"**
2. Click **"Auto-Allocate Now"**
3. System picks highest-priority patient → assigns to free bed

### Discharge a Patient
1. Select **"🚪 Discharge Patient"**
2. Choose the occupied bed from dropdown
3. Click **"Discharge"**

---

## 🔬 Data Structures Explained

### Min-Heap (Priority Queue) — `hospital_core.c`

```
Min-Heap tree:
         [Emergency P1]         ← ROOT (always served first)
        /               \
   [ICU P2]          [Emergency P1]  ← second arrival
   /
[General P3]
```

- **Insert patient** → add to end, `heapify_up()` → O(log n)
- **Extract patient** → remove root, `heapify_down()` → O(log n)
- **Tie-breaking** → same priority sorted by arrival time (FIFO)

### Singly Linked List — `hospital_core.c`

```
HEAD → [Bed1|Emg|Free] → [Bed2|ICU|Occ:P1001] → [Bed3|Gen|Free] → NULL
```

- **Add bed** → prepend to list → O(1)
- **Find free bed** → linear scan matching ward → O(n)
- **Discharge** → update node in-place → O(n) find + O(1) update

---

## 🏗️ Architecture

```
Streamlit GUI (app.py)
        ↕  Python function calls
hospital_bridge.py
        ↕  subprocess (stdin/stdout)
hospital_core.exe (C binary)
        ↕  file I/O
hospital_data.txt (persistence)
```

**Communication Protocol:**
- Python calls C with arguments: `hospital_core.exe add_patient 1001 John 1 Emergency`
- C responds on stdout: `OK|Patient 1001 (John) added to Emergency queue`
- Python parses response and updates GUI

---

## 📊 Commands Reference (C Binary)

| Command | Arguments | Description |
|---------|-----------|-------------|
| `add_patient` | `id name priority ward` | Add to heap |
| `add_bed` | `bed_id ward` | Add node to linked list |
| `auto_allocate` | — | Heap pop + list scan |
| `allocate_bed` | `bed_id patient_id` | Manual allocation |
| `discharge` | `bed_id` | Free a bed |
| `status` | — | All beds (list traversal) |
| `queue_status` | — | All waiting patients |
| `stats` | — | Summary counts |
| `reset` | — | Clear everything |

---

## 🧪 Test Cases

```bash
# Add beds
./hospital_core add_bed 1 Emergency
./hospital_core add_bed 2 ICU
./hospital_core add_bed 3 General

# Add patients (different priorities)
./hospital_core add_patient 101 John_Doe 3 General
./hospital_core add_patient 102 Jane_Smith 1 Emergency
./hospital_core add_patient 103 Bob_Kumar 2 ICU

# Check queue (should show: Jane first, Bob second, John third)
./hospital_core queue_status

# Auto allocate (should assign Jane to Bed 1)
./hospital_core auto_allocate

# Check beds
./hospital_core status
```

---

*Data Structures Lab | T3 Batch | Group 3*