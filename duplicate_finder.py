import os
import hashlib
import tkinter as tk
from tkinter import filedialog, messagebox
from send2trash import send2trash
import json
import datetime
import threading

# ---------- Core Logic ----------
def hash_file(filepath):
    """Generates an MD5 hash for a file's content."""
    hasher = hashlib.md5()
    try:
        with open(filepath, 'rb') as f:
            # Read the file in chunks to handle large files efficiently
            buf = f.read(65536)
            while len(buf) > 0:
                hasher.update(buf)
                buf = f.read(65536)
        return hasher.hexdigest()
    except Exception as e:
        print(f"Error hashing {filepath}: {e}")
        return None

def find_duplicates(directory):
    """Finds duplicate files in a directory by comparing their hashes."""
    hashes = {}
    for root, _, files in os.walk(directory):
        for name in files:
            filepath = os.path.join(root, name)
            if not os.path.exists(filepath):
                continue
            
            file_hash = hash_file(filepath)
            if not file_hash:
                continue

            # If the hash exists, append the current file to the list of duplicates for that hash.
            # If not, create a new list with the current file.
            if file_hash in hashes:
                hashes[file_hash].append(filepath)
            else:
                hashes[file_hash] = [filepath]

    # Now, filter the hashes dictionary to find groups with more than one file (i.e., duplicates)
    duplicate_groups = {h: files for h, files in hashes.items() if len(files) > 1}
    
    # We only want to display the duplicates, not the original.
    # We'll return a flat list containing all files in the duplicate groups except the first one.
    duplicates = []
    for files in duplicate_groups.values():
        duplicates.extend(files[1:])
        
    return duplicates

# ---------- GUI Actions ----------
def browse_directory():
    """Opens a dialog for the user to select a directory."""
    path = filedialog.askdirectory()
    if path:
        entry.delete(0, tk.END)
        entry.insert(0, path)

def scan_and_display():
    """Starts the scan in a new thread."""
    directory = entry.get()
    if not os.path.isdir(directory):
        messagebox.showerror("Invalid Path", "Please select a valid directory.")
        return

    # Disable the scan button to prevent multiple scans
    scan_btn.config(state="disabled")
    
    # Clear previous results and update status
    listbox.delete(0, tk.END)
    status_label.config(text="Scanning... Please wait.")

    # Start the scanning function in a new thread
    thread = threading.Thread(target=scan_thread, args=(directory,))
    thread.start()

def scan_thread(directory):
    """Function to be run in a separate thread."""
    duplicates = find_duplicates(directory)
    
    # Use root.after to update the GUI from the main thread
    root.after(0, update_gui_after_scan, duplicates)

def update_gui_after_scan(duplicates):
    """Updates the GUI once the scan is complete."""
    if not duplicates:
        status_label.config(text="No duplicates found.")
    else:
        for file in duplicates:
            listbox.insert(tk.END, file)
        status_label.config(text=f"Found {len(duplicates)} duplicate(s).")

    # Re-enable the scan button and dashboard button
    scan_btn.config(state="normal")
    dashboard_btn.config(state="normal")

def delete_selected():
    """Sends selected files from the listbox to the Recycle Bin."""
    selected_indices = listbox.curselection()
    if not selected_indices:
        messagebox.showinfo("No Selection", "Please select file(s) to delete.")
        return
        
    # Get a list of file paths to be deleted
    files_to_delete = [listbox.get(i) for i in selected_indices]
    
    # Safely delete the files using send2trash and log the action
    deleted_files = []
    for filepath in files_to_delete:
        try:
            send2trash(filepath)
            deleted_files.append(filepath)
        except Exception as e:
            print(f"Error deleting {filepath}: {e}")

    if deleted_files:
        save_restore_log(deleted_files)
        messagebox.showinfo("Deletion Complete", f"Successfully sent {len(deleted_files)} file(s) to the Recycle Bin.")
    
    # Re-scan the directory to update the list
    scan_and_display()

def save_restore_log(deleted_files):
    """Saves the list of deleted files and a timestamp to a JSON log file."""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log = {"timestamp": timestamp, "deleted": deleted_files}
    try:
        with open("restore_log.json", "w") as f:
            json.dump(log, f, indent=2)
    except Exception as e:
        messagebox.showerror("Log Save Failed", f"Could not save restore log.\n{e}")

def restore_from_log():
    """Loads and displays the last deletion log."""
    try:
        with open("restore_log.json", "r") as f:
            log = json.load(f)
        messagebox.showinfo(
            "Restore Info", 
            f"Restore log loaded:\n"
            f"Deleted at: {log['timestamp']}\n"
            f"Files: {len(log['deleted'])}"
        )
    except FileNotFoundError:
        messagebox.showerror("Restore Failed", "No restore log found.")
    except Exception as e:
        messagebox.showerror("Restore Failed", f"Could not load restore log.\n{e}")

def export_to_file():
    """Exports the list of displayed duplicates to a text file."""
    export_path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text Files", "*.txt")])
    if not export_path:
        return
    try:
        with open(export_path, "w") as f:
            for i in range(listbox.size()):
                f.write(listbox.get(i) + "\n")
        messagebox.showinfo("Export Complete", f"Exported to {export_path}")
    except Exception as e:
        messagebox.showerror("Export Failed", f"Could not export list.\n{e}")
        
def show_help():
    """Displays a help message box."""
    help_text = (
        "Duplicate Finder Help:\n\n"
        "- **Browse:** Select a folder to scan.\n"
        "- **Scan:** Finds duplicate files by comparing their content.\n"
        "- **Delete:** Safely sends selected files to the Recycle Bin.\n"
        "- **Export:** Saves the list of duplicates to a text file.\n"
        "- **Restore Log:** Shows details of the last deletion.\n"
        "- **Dashboard:** Displays a list of temporary and backup files.\n"
    )
    messagebox.showinfo("Help", help_text)

def show_about():
    """Displays the About message box."""
    about_text = (
        "Duplicate Finder v1.0\n"
        "Created by BB\n"
        "A safe, user-friendly cleanup tool for Windows."
    )
    messagebox.showinfo("About", about_text)

def find_clutter_files(directory):
    """Finds temporary and backup files in the specified directory."""
    clutter = []
    if not os.path.isdir(directory):
        return clutter
        
    for root, _, files in os.walk(directory):
        for name in files:
            if name.lower().startswith("temp") or name.lower().endswith(".bak"):
                clutter.append(os.path.join(root, name))
    return clutter

def show_dashboard():
    """Opens a new window to display clutter files."""
    directory = entry.get()
    if not os.path.isdir(directory):
        messagebox.showerror("Invalid Path", "Please select a valid directory first.")
        return
        
    clutter_files = find_clutter_files(directory)
    if not clutter_files:
        messagebox.showinfo("Dashboard", "No clutter files found in this directory.")
        return
        
    dash = tk.Toplevel(root)
    dash.title("Clutter Dashboard")
    dash.geometry("600x400")
    
    tk.Label(dash, text="Clutter Files:", font=("Helvetica", 12, "bold")).pack(pady=5)
    
    list_frame = tk.Frame(dash)
    list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    scrollbar = tk.Scrollbar(list_frame)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    dash_list = tk.Listbox(list_frame, width=80, height=15, yscrollcommand=scrollbar.set)
    dash_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.config(command=dash_list.yview)
    
    for f in clutter_files:
        dash_list.insert(tk.END, f)
        
# ---------- GUI Setup ----------
root = tk.Tk()
root.title("Duplicate Finder")
root.geometry("650x550")
root.resizable(width=False, height=False)

frame = tk.Frame(root)
frame.pack(pady=10)

tk.Label(frame, text="Directory to scan:").pack(side=tk.LEFT, padx=5)

entry = tk.Entry(frame, width=60)
entry.pack(side=tk.LEFT, padx=5)

browse_btn = tk.Button(frame, text="Browse", command=browse_directory)
browse_btn.pack(side=tk.LEFT)

scan_btn = tk.Button(root, text="Scan for Duplicates", command=scan_and_display)
scan_btn.pack(pady=5)

listbox_frame = tk.Frame(root)
listbox_frame.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

listbox = tk.Listbox(listbox_frame, selectmode=tk.MULTIPLE, width=80, height=15)
listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

# Add a scrollbar to the listbox
scrollbar = tk.Scrollbar(listbox_frame, command=listbox.yview)
scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
listbox.config(yscrollcommand=scrollbar.set)

button_frame = tk.Frame(root)
button_frame.pack(pady=10)

delete_btn = tk.Button(button_frame, text="Delete Selected", command=delete_selected)
delete_btn.pack(side=tk.LEFT, padx=5)

export_btn = tk.Button(button_frame, text="Export List", command=export_to_file)
export_btn.pack(side=tk.LEFT, padx=5)

restore_btn = tk.Button(button_frame, text="Restore Log", command=restore_from_log)
restore_btn.pack(side=tk.LEFT, padx=5)

dashboard_btn = tk.Button(button_frame, text="Show Dashboard", state="disabled", command=show_dashboard)
dashboard_btn.pack(side=tk.LEFT, padx=5)

help_btn = tk.Button(button_frame, text="Help", command=show_help)
help_btn.pack(side=tk.LEFT, padx=5)

about_btn = tk.Button(button_frame, text="About", command=show_about)
about_btn.pack(side=tk.LEFT, padx=5)

status_label = tk.Label(root, text="Ready", anchor="w")
status_label.pack(fill=tk.X, padx=10, pady=(0, 10))

root.mainloop()