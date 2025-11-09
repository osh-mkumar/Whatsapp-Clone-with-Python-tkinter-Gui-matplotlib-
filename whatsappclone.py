import tkinter as tk
from tkinter import ttk, messagebox, Toplevel
import json
import os
import time
from datetime import datetime, timedelta

# --- Prerequisites ---
# This script requires external libraries:
# pip install matplotlib numpy tkcalendar
# ---------------------

# Try to import plotting libraries
try:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    import matplotlib.dates as mdates
    import numpy as np
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    print("Warning: Matplotlib/Numpy not found. Graphs will be disabled. Run 'pip install matplotlib numpy'")


# Try to import calendar library
try:
    from tkcalendar import Calendar, DateEntry
    TKCALENDAR_AVAILABLE = True
except ImportError:
    TKCALENDAR_AVAILABLE = False
    print("Warning: tkcalendar not found. Calendar features will be disabled. Run 'pip install tkcalendar'")

# --- Default Mock Data ---
# This structure will be used to create the JSON file if one doesn't exist
# --- NEW: Added timestamps to all messages for timeline feature ---
DEFAULT_DATA = {
    "contacts": {
        "user1": {"name": "Osh ManojKumar", "type": "contact", "tags": ["friends"]},
        "user2": {"name": "Nisheet Lad", "type": "contact", "tags": ["work"]},
        "user3": {"name": "Reena ManojKumar", "type": "contact", "tags": ["family"]},
        "user4": {"name": "Atharva", "type": "contact", "tags": ["work", "friends"]},
    },
    "groups": {
        "group1": {"name": "Project Team", "type": "group", "tags": ["work"], "members": ["user1", "user2", "user4"]},
        "group2": {"name": "Family Hangout", "type": "group", "tags": ["family"], "members": ["user1", "user3"]},
        "group3": {"name": "Weekend Warriors", "type": "group", "tags": ["friends"], "members": ["user1", "user4"]},
    },
    "chats": {
        "user1": [
            {"sender": "Osh ManojKumar", "content": "Hey! How's it going?", "timestamp": (datetime.now() - timedelta(days=2)).isoformat()},
            {"sender": "Me", "content": "Pretty good, thanks! You?", "timestamp": (datetime.now() - timedelta(days=2, hours=1)).isoformat()}
        ],
        "group1": [
            {"sender": "Nisheet Lad", "content": "Don't forget the deadline is Friday.", "timestamp": (datetime.now() - timedelta(days=3)).isoformat()},
            {"sender": "Atharva", "content": "Working on it now.", "timestamp": (datetime.now() - timedelta(days=2)).isoformat()},
            {"sender": "Me", "content": "I'll send my part by EOD.", "timestamp": (datetime.now() - timedelta(days=1)).isoformat()}
        ],
        "group2": [
            {"sender": "Reena ManojKumar", "content": "Dinner this weekend?", "timestamp": (datetime.now() - timedelta(hours=5)).isoformat()},
            {"sender": "Me", "content": "Sounds good! Saturday?", "timestamp": (datetime.now() - timedelta(hours=4)).isoformat()}
        ]
    },
    "events": [
        {
            "id": f"evt_{int(time.time())}",
            "title": "Project Deadline",
            "date": datetime.today().strftime('%Y-%m-%d'),
            "group_id": "group1",
            "description": "Final project submission"
        }
    ]
}

# --- Main Application Class ---
class WhatsAppConceptApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("WhatsApp Concept (Tkinter)")
        self.geometry("1100x700+50+50") # Increased size
        self.configure(bg="#ECE5DD")

        self.current_selected_id = None
        self.db_file = 'whatsapp_data.json'
        
        # This will hold all app data (contacts, groups, chats, events)
        self.db = {} 
        self.all_users = {}
        self.all_tags = []
        self.filter_vars = {}
        self.contact_widgets = {} # To keep track of contact row widgets
        self.search_entry = None

        self.load_data()
        self.create_styles()
        self.create_widgets()
        self.populate_contact_list()
        
        # --- Add confirmation on close ---
        self.protocol("WM_DELETE_WINDOW", self.on_app_close)

    def on_app_close(self):
        if messagebox.askyesno("Quit", "Are you sure you want to quit?"):
            self.destroy()

    # --- Data Handling (JSON Backend) ---

    def load_data(self):
        """Loads data from JSON file, or creates it from default data."""
        if os.path.exists(self.db_file):
            try:
                with open(self.db_file, 'r') as f:
                    self.db = json.load(f)
                # Ensure all keys exist
                for key in DEFAULT_DATA.keys():
                    if key not in self.db:
                        self.db[key] = DEFAULT_DATA[key]
                # --- NEW: Check for timestamps in old messages ---
                for chat_log in self.db["chats"].values():
                    for msg in chat_log:
                        if "timestamp" not in msg:
                            msg["timestamp"] = datetime.now().isoformat() # Backfill old messages
            except json.JSONDecodeError:
                messagebox.showerror("Error", "Failed to load data file. Creating a new one.")
                self.db = DEFAULT_DATA
        else:
            self.db = DEFAULT_DATA
            
        self.all_users = {**self.db["contacts"], **self.db["groups"]}
        self.all_tags = sorted(list(set(tag for item in self.all_users.values() for tag in item.get("tags", []))))
        
        # Save any corrections or defaults
        self.save_data() 

    def save_data(self):
        """Saves the current state of self.db to the JSON file."""
        try:
            with open(self.db_file, 'w') as f:
                json.dump(self.db, f, indent=4)
        except PermissionError:
            messagebox.showerror("Error", "Could not write to data file. Is it read-only?")
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred while saving data: {e}")

    # --- UI Creation ---

    def create_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        
        # Colors
        self.bg_color = "#ECE5DD"
        self.left_panel_bg = "#F5F5F5"
        self.right_panel_bg = "#FFFFFF"
        self.header_bg = "#00A884"
        self.text_color = "#333333"
        self.button_bg = "#075E54"
        self.button_fg = "#FFFFFF"
        self.selected_bg = "#E0E0E0"
        self.hover_bg = "#EEEEEE" # --- NEW: Hover color ---
        
        self.configure(bg=self.bg_color)

        style.configure("TFrame", background=self.bg_color)
        style.configure("Left.TFrame", background=self.left_panel_bg)
        style.configure("Right.TFrame", background=self.right_panel_bg)
        style.configure("Header.TFrame", background=self.header_bg)
        
        style.configure("TLabel", background=self.bg_color, foreground=self.text_color, font=("Arial", 10))
        style.configure("Header.TLabel", background=self.header_bg, foreground=self.button_fg, font=("Arial", 14, "bold"))
        style.configure("List.TLabel", background=self.left_panel_bg, foreground=self.text_color, font=("Arial", 11))
        
        style.configure("TButton", background=self.button_bg, foreground=self.button_fg, font=("Arial", 9), padding=5)
        style.map("TButton", background=[("active", "#128C7E")])

        style.configure("Small.TButton", font=("Arial", 8), padding=3)

        style.configure("TCheckbutton", background=self.left_panel_bg, font=("Arial", 9))
        
        style.configure("TListbox", font=("Arial", 11), borderwidth=0, relief="flat")
        
        style.configure("TEntry", font=("Arial", 10), padding=5)
        
        # Style for the contact rows
        style.configure("ContactRow.TFrame", background=self.left_panel_bg)
        style.configure("ContactRow.TLabel", background=self.left_panel_bg, font=("Arial", 11, "bold"))
        style.configure("Selected.ContactRow.TFrame", background=self.selected_bg)
        style.configure("Selected.ContactRow.TLabel", background=self.selected_bg, font=("Arial", 11, "bold"))
        
        # --- NEW: Hover styles ---
        style.configure("Hover.ContactRow.TFrame", background=self.hover_bg)
        style.configure("Hover.ContactRow.TLabel", background=self.hover_bg, font=("Arial", 11, "bold"))

        # --- REMOVED Custom Scrollbar Style ---
        # --- REMOVED PanedWindow Style ---
        # style.configure("TPanedwindow", background=self.bg_color)


    def create_widgets(self):
        # --- REVERTED TO Main Frame ---
        main_frame = ttk.Frame(self, style="TFrame")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Left Panel (Contacts, Groups, Filters)
        self.left_panel = ttk.Frame(main_frame, width=350, style="Left.TFrame") 
        self.left_panel.pack(side=tk.LEFT, fill=tk.Y, pady=5, padx=(0, 2)) # Added padding
        self.left_panel.pack_propagate(False)

        # Right Panel (Chat, Features)
        self.right_panel = ttk.Frame(main_frame, style="TFrame")
        self.right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, pady=5, padx=(2, 0)) # Added padding
        
        # --- REMOVED PanedWindow add ---
        
        self.create_left_panel()
        self.create_right_panel()

    def create_left_panel(self):
        
        # --- NEW: Search Bar ---
        search_frame = ttk.Frame(self.left_panel, style="Left.TFrame")
        search_frame.pack(pady=10, padx=10, fill=tk.X)
        
        ttk.Label(search_frame, text="Search:", style="List.TLabel", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.search_entry = ttk.Entry(search_frame, font=("Arial", 10))
        self.search_entry.pack(fill=tk.X, pady=(2, 5))
        # Bind key release to update the list as the user types
        self.search_entry.bind("<KeyRelease>", self.populate_contact_list)
        
        # Filter Frame
        filter_frame = ttk.Frame(self.left_panel, style="Left.TFrame")
        filter_frame.pack(pady=0, padx=10, fill=tk.X) # Removed top padding
        
        ttk.Label(filter_frame, text="Filter by Tag:", style="List.TLabel", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        
        self.tags_frame = ttk.Frame(filter_frame, style="Left.TFrame")
        self.tags_frame.pack(fill=tk.X, pady=5)
        
        self.rebuild_filter_ui()
        
        # This button now applies both search and tags
        ttk.Button(filter_frame, text="Apply Filters", command=self.populate_contact_list).pack(fill=tk.X, pady=5)

        # --- NEW: Add/Create Buttons ---
        add_frame = ttk.Frame(self.left_panel, style="Left.TFrame")
        add_frame.pack(fill=tk.X, padx=10, pady=(5,0))
        
        ttk.Button(add_frame, text="New Contact", command=self.show_new_contact_popup).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 2))
        ttk.Button(add_frame, text="New Group", command=self.show_new_group_popup).pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(2, 0))

        # --- Calendar Button (with check) ---
        if TKCALENDAR_AVAILABLE:
            ttk.Button(self.left_panel, text="Open Calendar", command=self.show_calendar_view).pack(fill=tk.X, padx=10, pady=(5,5)) # Added padding

        # --- REBUILT Contact List ---
        list_container = ttk.Frame(self.left_panel, style="Left.TFrame")
        list_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        self.contact_canvas = tk.Canvas(list_container, bg=self.left_panel_bg, borderwidth=0, highlightthickness=0)
        
        # --- Use DEFAULT Scrollbar Style ---
        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=self.contact_canvas.yview)
        
        self.contact_list_frame = ttk.Frame(self.contact_canvas, style="Left.TFrame")
        self.contact_canvas.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.contact_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.canvas_window = self.contact_canvas.create_window((0, 0), window=self.contact_list_frame, anchor="nw")

        self.contact_list_frame.bind("<Configure>", self.on_frame_configure)
        self.contact_canvas.bind("<Configure>", self.on_canvas_configure)

    def on_frame_configure(self, event):
        """Update scrollregion to match the size of the inner frame."""
        self.contact_canvas.configure(scrollregion=self.contact_canvas.bbox("all"))

    def on_canvas_configure(self, event):
        """Update the inner frame's width to match the canvas."""
        self.contact_canvas.itemconfig(self.canvas_window, width=event.width)

    def rebuild_filter_ui(self):
        for widget in self.tags_frame.winfo_children():
            widget.destroy()
        self.filter_vars.clear()
        
        for i, tag in enumerate(self.all_tags):
            var = tk.BooleanVar()
            cb = ttk.Checkbutton(self.tags_frame, text=tag.capitalize(), variable=var, style="TCheckbutton")
            cb.grid(row=i // 2, column=i % 2, sticky=tk.W, padx=2)
            self.filter_vars[tag] = var

    def create_right_panel(self):
        # Header
        self.right_header = ttk.Frame(self.right_panel, height=60, style="Header.TFrame")
        self.right_header.pack(fill=tk.X)
        self.right_header.pack_propagate(False)
        
        self.header_label = ttk.Label(self.right_header, text="Select a chat", style="Header.TLabel")
        self.header_label.pack(side=tk.LEFT, padx=15, pady=15)
        
        self.header_buttons_frame = ttk.Frame(self.right_header, style="Header.TFrame")
        self.header_buttons_frame.pack(side=tk.RIGHT, padx=10, pady=10)

        # Main content area
        self.right_content = ttk.Frame(self.right_panel, style="Right.TFrame")
        self.right_content.pack(fill=tk.BOTH, expand=True)
        
        self.welcome_label = ttk.Label(
            self.right_content, 
            text="Welcome!\n\nSelect a contact or group to start chatting\nor open the calendar.", 
            style="TLabel", 
            font=("Arial", 16, "bold"), # Made text bigger
            background=self.right_panel_bg,
            justify=tk.CENTER
        )
        self.welcome_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

    # --- Contact List Logic ---

    def populate_contact_list(self, event=None):
        """Filters and displays contacts based on search AND tags."""
        # Clear old widgets
        for widget in self.contact_list_frame.winfo_children():
            widget.destroy()
        self.contact_widgets.clear()
        
        # Get filter values
        search_term = self.search_entry.get().lower() if self.search_entry else ""
        active_filters = {tag for tag, var in self.filter_vars.items() if var.get()}
        
        colors = ["#1ABC9C", "#2ECC71", "#3498DB", "#9B59B6", "#E67E22", "#E74C3C", "#F1C40F", "#7F8C8D"]
        
        i = 0
        for user_id, user_data in self.all_users.items():
            user_tags = set(user_data.get("tags", []))
            
            # --- Apply both filters ---
            search_match = (not search_term) or (search_term in user_data["name"].lower())
            tag_match = (not active_filters) or (active_filters.intersection(user_tags))
            
            if search_match and tag_match:
                color = colors[i % len(colors)]
                self.create_contact_row(self.contact_list_frame, user_id, user_data, color)
                i += 1
        
        # Re-highlight the selected contact if it's still in the list
        self.highlight_current_contact()

    # --- NEW: Hover effect methods ---
    def on_contact_enter(self, event, user_id):
        if user_id in self.contact_widgets and user_id != self.current_selected_id:
            widgets = self.contact_widgets[user_id]
            widgets["frame"].configure(style="Hover.ContactRow.TFrame")
            widgets["label"].configure(style="Hover.ContactRow.TLabel")
            widgets["icon"].configure(bg=self.hover_bg)

    def on_contact_leave(self, event, user_id):
        if user_id in self.contact_widgets and user_id != self.current_selected_id:
            widgets = self.contact_widgets[user_id]
            widgets["frame"].configure(style="ContactRow.TFrame")
            widgets["label"].configure(style="ContactRow.TLabel")
            widgets["icon"].configure(bg=self.left_panel_bg)

    def create_contact_row(self, parent, user_id, user_data, color):
        """Creates a single contact row widget."""
        
        # Main row frame
        row_frame = ttk.Frame(parent, style="ContactRow.TFrame")
        row_frame.pack(fill=tk.X, expand=True, pady=1, padx=1)
        
        # Icon Canvas
        icon_canvas = tk.Canvas(row_frame, width=40, height=40, bg=self.left_panel_bg, borderwidth=0, highlightthickness=0)
        
        # Get initials
        name = user_data["name"]
        initials = "".join([n[0] for n in name.split()[:2]]).upper()
        
        # Draw circle and text
        icon_canvas.create_oval(5, 5, 38, 38, fill=color, outline=color)
        icon_canvas.create_text(21, 21, text=initials, fill="white", font=("Arial", 12, "bold"))
        icon_canvas.pack(side=tk.LEFT, padx=10, pady=5)
        
        # Name Label
        name_label = ttk.Label(row_frame, text=name, style="ContactRow.TLabel")
        name_label.pack(side=tk.LEFT, padx=5, pady=5, anchor=tk.W)
        
        # Store widget for selection highlighting
        self.contact_widgets[user_id] = {
            "frame": row_frame,
            "icon": icon_canvas,
            "label": name_label
        }
        
        # --- Bind click event ---
        def on_click(event, uid=user_id):
            self.on_contact_select(uid)
            
        row_frame.bind("<Button-1>", on_click)
        icon_canvas.bind("<Button-1>", on_click)
        name_label.bind("<Button-1>", on_click)

        # --- Bind NEW hover events ---
        hover_enter_cmd = lambda e, uid=user_id: self.on_contact_enter(e, uid)
        hover_leave_cmd = lambda e, uid=user_id: self.on_contact_leave(e, uid)
        
        row_frame.bind("<Enter>", hover_enter_cmd)
        row_frame.bind("<Leave>", hover_leave_cmd)
        icon_canvas.bind("<Enter>", hover_enter_cmd)
        icon_canvas.bind("<Leave>", hover_leave_cmd)
        name_label.bind("<Enter>", hover_enter_cmd)
        name_label.bind("<Leave>", hover_leave_cmd)


    def on_contact_select(self, user_id):
        if not user_id:
            return
        
        self.highlight_current_contact(user_id)
        self.update_right_panel(user_id, self.all_users[user_id])

    def highlight_current_contact(self, user_id=None):
        """Applies selection highlight to the specified user_id."""
        if user_id:
            self.current_selected_id = user_id
        
        if not self.current_selected_id:
            return

        for uid, widgets in self.contact_widgets.items():
            if uid == self.current_selected_id:
                widgets["frame"].configure(style="Selected.ContactRow.TFrame")
                widgets["label"].configure(style="Selected.ContactRow.TLabel")
                widgets["icon"].configure(bg=self.selected_bg)
            else:
                widgets["frame"].configure(style="ContactRow.TFrame")
                widgets["label"].configure(style="ContactRow.TLabel")
                widgets["icon"].configure(bg=self.left_panel_bg)

    # --- Right Panel Logic (Chat, Stats, Events) ---

    def update_right_panel(self, user_id, user_data):
        self.header_label.config(text=user_data["name"])
        
        for widget in self.header_buttons_frame.winfo_children():
            widget.destroy()
        for widget in self.right_content.winfo_children(): # This loop destroys all previous content
            widget.destroy()

        # Add feature buttons to header
        # --- NEW: Edit Name Button ---
        ttk.Button(self.header_buttons_frame, text="Edit Name", style="Small.TButton", command=self.show_edit_name_popup).pack(side=tk.RIGHT, padx=2)
        ttk.Button(self.header_buttons_frame, text="Manage Tags", style="Small.TButton", command=self.show_tag_manager).pack(side=tk.RIGHT, padx=2)
        
        if user_data["type"] == "group":
            if MATPLOTLIB_AVAILABLE:
                ttk.Button(self.header_buttons_frame, text="Group Stats", style="Small.TButton", command=self.show_group_stats).pack(side=tk.RIGHT, padx=2)
            if TKCALENDAR_AVAILABLE:
                ttk.Button(self.header_buttons_frame, text="Plan Event", style="Small.TButton", command=self.show_event_planner).pack(side=tk.RIGHT, padx=2)
        else: # Contact
            if MATPLOTLIB_AVAILABLE:
                ttk.Button(self.header_buttons_frame, text="Chat Stats", style="Small.TButton", command=self.show_chat_stats).pack(side=tk.RIGHT, padx=2)
        
        # --- Chat History Display (with NEW Bubble Styles) ---
        chat_display_frame = ttk.Frame(self.right_content, style="Right.TFrame")
        chat_display_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        chat_text = tk.Text(chat_display_frame, wrap=tk.WORD, state="disabled", bg=self.right_panel_bg, font=("Arial", 10), borderwidth=0, highlightthickness=0)
        
        # --- Use DEFAULT Scrollbar Style ---
        chat_scroll = ttk.Scrollbar(chat_display_frame, orient="vertical", command=chat_text.yview)
        chat_text.configure(yscrollcommand=chat_scroll.set)
        
        chat_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        chat_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # --- Define Chat Bubble Styles ---
        chat_text.tag_configure("me_bubble", justify='right', background="#DCF8C6", relief="flat", lmargin1=50, lmargin2=50, rmargin=10, spacing1=5, spacing3=5, wrap="word")
        chat_text.tag_configure("other_bubble", justify='left', background="#F0F0F0", relief="flat", lmargin1=10, lmargin2=10, rmargin=50, spacing1=5, spacing3=5, wrap="word")
        chat_text.tag_configure("sender_name", font=("Arial", 9, "bold"), foreground="#075E54", justify='left', lmargin1=10, rmargin=50, spacing3=0)
        chat_text.tag_configure("spacing", spacing3=10)


        chat_text.config(state="normal")
        chat_text.delete("1.0", tk.END)
        
        # --- Load REAL chat log from DB ---
        chat_log = self.db["chats"].get(user_id, [])
        if not chat_log:
            chat_text.insert(tk.END, "No messages yet...")
        else:
            for msg in chat_log:
                if msg['sender'] == 'Me':
                    chat_text.insert(tk.END, f"{msg['content']}\n", "me_bubble")
                else:
                    # Show sender name in groups
                    if user_data["type"] == "group":
                         chat_text.insert(tk.END, f"{msg['sender']}\n", "sender_name")
                    chat_text.insert(tk.END, f"{msg['content']}\n", "other_bubble")
                
                chat_text.insert(tk.END, "\n", "spacing") # Add space between bubbles
        
        chat_text.see(tk.END) 
        chat_text.config(state="disabled")
        
        # --- Message Entry Box ---
        entry_frame = ttk.Frame(self.right_content, style="Right.TFrame")
        entry_frame.pack(fill=tk.X, padx=15, pady=(0, 15))
        
        self.message_entry = ttk.Entry(entry_frame, font=("Arial", 10))
        self.message_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.message_entry.bind("<Return>", self.send_message)
        
        self.send_button = ttk.Button(entry_frame, text="Send", command=self.send_message)
        self.send_button.pack(side=tk.RIGHT, padx=5)

    def send_message(self, event=None):
        msg_content = self.message_entry.get()
        if not msg_content.strip() or not self.current_selected_id:
            return
        
        # --- Save message to DB (with NEW timestamp) ---
        new_msg = {
            "sender": "Me", 
            "content": msg_content, 
            "timestamp": datetime.now().isoformat()
        }
        
        if self.current_selected_id not in self.db["chats"]:
            self.db["chats"][self.current_selected_id] = []
            
        self.db["chats"][self.current_selected_id].append(new_msg)
        self.save_data()
            
        self.message_entry.delete(0, tk.END)
        self.update_right_panel(self.current_selected_id, self.all_users[self.current_selected_id])

    # --- NEW: Add Contact Popup ---
    def show_new_contact_popup(self):
        win = Toplevel(self)
        win.title("Create New Contact")
        win.geometry("350x200+200+200")
        win.transient(self); win.grab_set()

        main_frame = ttk.Frame(win, padding=15); main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="Contact Name:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        name_entry = ttk.Entry(main_frame)
        name_entry.pack(fill=tk.X, pady=5)
        
        ttk.Label(main_frame, text="Tags (comma-separated):", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        tags_entry = ttk.Entry(main_frame)
        tags_entry.pack(fill=tk.X, pady=5)

        def save_contact():
            name = name_entry.get().strip()
            if not name:
                messagebox.showwarning("Input Error", "Name cannot be empty.", parent=win)
                return
            
            # Check if name already exists
            for contact in self.db["contacts"].values():
                if contact["name"].lower() == name.lower():
                    messagebox.showwarning("Input Error", "A contact with this name already exists.", parent=win)
                    return

            new_id = f"user_{int(time.time())}"
            tags_list = [t.strip().lower() for t in tags_entry.get().split(',') if t.strip()]
            
            new_contact = {
                "name": name,
                "type": "contact",
                "tags": tags_list
            }
            
            self.db["contacts"][new_id] = new_contact
            self.save_data()
            self.load_data() # Refresh all_users
            self.update_all_tags_list() # Refresh tag filters
            self.populate_contact_list() # Refresh UI
            
            messagebox.showinfo("Success", f"Contact '{name}' created.", parent=win)
            win.destroy()

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10,0))
        ttk.Button(button_frame, text="Save", command=save_contact).pack(side=tk.RIGHT)
        ttk.Button(button_frame, text="Cancel", command=win.destroy).pack(side=tk.RIGHT, padx=5)

    # --- NEW: Add Group Popup ---
    def show_new_group_popup(self):
        win = Toplevel(self)
        win.title("Create New Group")
        win.geometry("400x450+200+200")
        win.transient(self); win.grab_set()

        main_frame = ttk.Frame(win, padding=15); main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="Group Name:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        name_entry = ttk.Entry(main_frame)
        name_entry.pack(fill=tk.X, pady=5)
        
        ttk.Label(main_frame, text="Tags (comma-separated):", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        tags_entry = ttk.Entry(main_frame)
        tags_entry.pack(fill=tk.X, pady=5)
        
        ttk.Label(main_frame, text="Select Members:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10,0))
        
        members_frame = ttk.Frame(main_frame)
        members_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        member_listbox = tk.Listbox(members_frame, selectmode=tk.MULTIPLE, exportselection=False)
        member_scrollbar = ttk.Scrollbar(members_frame, orient="vertical", command=member_listbox.yview)
        member_listbox.configure(yscrollcommand=member_scrollbar.set)
        
        member_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        member_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Store mapping of listbox index to user_id
        self.listbox_to_userid = {}
        idx = 0
        for user_id, contact in self.db["contacts"].items():
            member_listbox.insert(tk.END, contact["name"])
            self.listbox_to_userid[idx] = user_id
            idx += 1

        def save_group():
            name = name_entry.get().strip()
            if not name:
                messagebox.showwarning("Input Error", "Group name cannot be empty.", parent=win)
                return
            
            # Check if name already exists
            for group in self.db["groups"].values():
                if group["name"].lower() == name.lower():
                    messagebox.showwarning("Input Error", "A group with this name already exists.", parent=win)
                    return

            selected_indices = member_listbox.curselection()
            if not selected_indices:
                messagebox.showwarning("Input Error", "Please select at least one member.", parent=win)
                return
                
            member_ids = [self.listbox_to_userid[i] for i in selected_indices]
            
            new_id = f"group_{int(time.time())}"
            tags_list = [t.strip().lower() for t in tags_entry.get().split(',') if t.strip()]
            
            new_group = {
                "name": name,
                "type": "group",
                "tags": tags_list,
                "members": member_ids
            }
            
            self.db["groups"][new_id] = new_group
            self.save_data()
            self.load_data() # Refresh all_users
            self.update_all_tags_list() # Refresh tag filters
            self.populate_contact_list() # Refresh UI
            
            messagebox.showinfo("Success", f"Group '{name}' created.", parent=win)
            win.destroy()

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10,0))
        ttk.Button(button_frame, text="Save Group", command=save_group).pack(side=tk.RIGHT)
        ttk.Button(button_frame, text="Cancel", command=win.destroy).pack(side=tk.RIGHT, padx=5)

    def show_edit_name_popup(self):
        if not self.current_selected_id: return
        
        user_id = self.current_selected_id
        user_data = self.all_users[user_id]
        old_name = user_data["name"]

        win = Toplevel(self)
        win.title(f"Edit Name")
        win.geometry("350x150+200+200")
        win.transient(self); win.grab_set()

        main_frame = ttk.Frame(win, padding=15); main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="New Name:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        
        name_entry = ttk.Entry(main_frame)
        name_entry.pack(fill=tk.X, pady=5)
        name_entry.insert(0, old_name)

        def save_name():
            new_name = name_entry.get().strip()
            if not new_name:
                messagebox.showwarning("Input Error", "Name cannot be empty.", parent=win)
                return
            
            if new_name == old_name:
                win.destroy()
                return

            # --- Find and update in the correct DB location ---
            if user_id in self.db["contacts"]:
                self.db["contacts"][user_id]["name"] = new_name
            elif user_id in self.db["groups"]:
                self.db["groups"][user_id]["name"] = new_name
            else:
                messagebox.showerror("Error", "Could not find user to update.", parent=win)
                return

            # --- Find and replace name in ALL chat logs ---
            for chat_id, messages in self.db["chats"].items():
                for msg in messages:
                    if msg["sender"] == old_name:
                        msg["sender"] = new_name
            
            # --- Save, Reload, and Refresh ---
            self.save_data()
            self.load_data() # Reload all in-memory data
            self.populate_contact_list() # Rebuild left panel
            
            # Re-select and refresh right panel
            if self.current_selected_id:
                self.update_right_panel(self.current_selected_id, self.all_users[self.current_selected_id])
                self.highlight_current_contact()

            messagebox.showinfo("Success", "Name updated successfully.", parent=win)
            win.destroy()

        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10,0))
        ttk.Button(button_frame, text="Save", command=save_name).pack(side=tk.RIGHT)
        ttk.Button(button_frame, text="Cancel", command=win.destroy).pack(side=tk.RIGHT, padx=5)


    def show_tag_manager(self):
        if not self.current_selected_id: return
        user_data = self.all_users[self.current_selected_id]
        
        win = Toplevel(self)
        win.title(f"Manage Tags for {user_data['name']}")
        win.geometry("350x250+200+200")
        win.transient(self); win.grab_set()

        main_frame = ttk.Frame(win, padding=15); main_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(main_frame, text="Current Tags:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        tags_list_frame = ttk.Frame(main_frame); tags_list_frame.pack(fill=tk.X, pady=5)
        
        current_tags_list = tk.Listbox(tags_list_frame, height=5)
        current_tags_list.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        for tag in user_data.get("tags", []):
            current_tags_list.insert(tk.END, tag)
            
        def remove_tag():
            selection = current_tags_list.curselection()
            if selection:
                tag_to_remove = current_tags_list.get(selection[0])
                if tag_to_remove in user_data["tags"]:
                    user_data["tags"].remove(tag_to_remove)
                    self.save_data() # Save change to JSON
                    current_tags_list.delete(selection[0])
                    messagebox.showinfo("Success", f"Tag '{tag_to_remove}' removed.", parent=win)
                    self.update_all_tags_list(); self.populate_contact_list() 
        
        ttk.Button(tags_list_frame, text="Remove", command=remove_tag).pack(side=tk.RIGHT, padx=5)
        
        ttk.Label(main_frame, text="Add New Tag:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10, 0))
        add_frame = ttk.Frame(main_frame); add_frame.pack(fill=tk.X, pady=5)
        new_tag_entry = ttk.Entry(add_frame); new_tag_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        def add_tag():
            new_tag = new_tag_entry.get().strip().lower()
            if "tags" not in user_data: user_data["tags"] = []
                
            if new_tag and new_tag not in user_data["tags"]:
                user_data["tags"].append(new_tag)
                self.save_data() # Save change to JSON
                current_tags_list.insert(tk.END, new_tag)
                new_tag_entry.delete(0, tk.END)
                messagebox.showinfo("Success", f"Tag '{new_tag}' added.", parent=win)
                self.update_all_tags_list(); self.populate_contact_list()
            elif not new_tag: messagebox.showwarning("Input Error", "Tag cannot be empty.", parent=win)
            else: messagebox.showwarning("Input Error", "Tag already exists.", parent=win)

        ttk.Button(add_frame, text="Add", command=add_tag).pack(side=tk.RIGHT, padx=5)
        ttk.Button(main_frame, text="Close", command=win.destroy).pack(side=tk.BOTTOM, pady=(20, 0))

    def update_all_tags_list(self):
        self.all_tags = sorted(list(set(tag for item in self.all_users.values() for tag in item.get("tags", []))))
        self.rebuild_filter_ui()

    def show_event_planner(self):
        if not TKCALENDAR_AVAILABLE:
            messagebox.showerror("Feature Disabled", "Please install 'tkcalendar' to use this feature.")
            return
        for widget in self.right_content.winfo_children(): widget.destroy()
        user_data = self.all_users[self.current_selected_id]

        frame = ttk.Frame(self.right_content, style="Right.TFrame", padding=20)
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text=f"Plan Event for {user_data['name']}", font=("Arial", 16, "bold"), background=self.right_panel_bg).pack(pady=(0, 20), anchor=tk.W)

        form_frame = ttk.Frame(frame, style="Right.TFrame"); form_frame.pack(fill=tk.X)
        
        ttk.Label(form_frame, text="Event Name:", style="TLabel", background=self.right_panel_bg).grid(row=0, column=0, sticky=tk.W, pady=5, padx=5)
        event_name_entry = ttk.Entry(form_frame); event_name_entry.grid(row=0, column=1, sticky=tk.EW, pady=5, padx=5)
        
        # --- Use DateEntry instead of plain text ---
        ttk.Label(form_frame, text="Date:", style="TLabel", background=self.right_panel_bg).grid(row=1, column=0, sticky=tk.W, pady=5, padx=5)
        date_entry = DateEntry(form_frame, date_pattern='y-mm-dd', width=12, background='darkblue', foreground='white', borderwidth=2)
        date_entry.grid(row=1, column=1, sticky=tk.W, pady=5, padx=5)

        ttk.Label(form_frame, text="Description:", style="TLabel", background=self.right_panel_bg).grid(row=3, column=0, sticky=tk.NW, pady=5, padx=5)
        desc_text = tk.Text(form_frame, height=5, width=40, font=("Arial", 10)); desc_text.grid(row=3, column=1, sticky=tk.EW, pady=5, padx=5)
        
        form_frame.columnconfigure(1, weight=1)

        def send_invites():
            event_name = event_name_entry.get()
            event_date = date_entry.get_date().strftime('%Y-%m-%d') # Get formatted date
            event_desc = desc_text.get("1.0", tk.END).strip()
            
            if not event_name or not event_date:
                messagebox.showwarning("Incomplete Form", "Please fill out event name and date.", parent=frame)
                return

            # --- Save event to DB ---
            new_event = {
                "id": f"evt_{int(time.time())}",
                "title": event_name,
                "date": event_date,
                "group_id": self.current_selected_id,
                "description": event_desc
            }
            self.db["events"].append(new_event)
            self.save_data()
            
            messagebox.showinfo("Event Planner", f"Event '{event_name}' created for {event_date} and added to calendar.", parent=frame)
            self.update_right_panel(self.current_selected_id, user_data)

        ttk.Button(frame, text="Send Invites & Add to Calendar", command=send_invites).pack(pady=20, anchor=tk.W)

    # --- Statistics Generation (Dynamic) ---

    def analyze_chat_log(self, chat_log, analysis_type="contact", contact_name=None):
        """Analyzes a chat log and returns statistics."""
        sender_counts = {}
        word_counts = {}
        sender_msg_lengths = {} # --- NEW: for avg length
        timeline = {} # --- NEW: for timeline graph
        
        for msg in chat_log:
            sender = msg["sender"]
            content = msg["content"]
            
            # --- Count sender ---
            if analysis_type == "contact":
                # In 1-on-1, map "not-Me" to the contact's name
                mapped_sender = "Me" if sender == "Me" else contact_name
                sender_counts[mapped_sender] = sender_counts.get(mapped_sender, 0) + 1
            else: # group
                sender_counts[sender] = sender_counts.get(sender, 0) + 1
            
            # --- NEW: Track message lengths ---
            sender_msg_lengths.setdefault(sender, []).append(len(content))
            
            # --- NEW: Track timeline ---
            timestamp_str = msg.get("timestamp")
            if timestamp_str:
                try:
                    # --- MORE ROBUST PARSING ---
                    # Try ISO format first
                    dt = datetime.fromisoformat(timestamp_str)
                    date_str = dt.strftime('%Y-%m-%d')
                    timeline[date_str] = timeline.get(date_str, 0) + 1
                except (ValueError, TypeError):
                    # Fallback for other potential formats or bad data
                    print(f"Warning: Could not parse timestamp: {timestamp_str}")

            # --- Count words (simple topic analysis) ---
            words = content.lower().split()
            for word in words:
                # Simple stop-word list
                if word in ["is", "a", "to", "the", "and", "it", "you", "me", "i", "for", "on", "in"]:
                    continue
                word_counts[word] = word_counts.get(word, 0) + 1
        
        # Sort topics by frequency
        sorted_topics = sorted(word_counts.items(), key=lambda item: item[1], reverse=True)
        
        # --- NEW: Calculate Averages ---
        avg_lengths = {s: sum(l) / len(l) if l else 0 for s, l in sender_msg_lengths.items()}
        
        return sender_counts, sorted_topics, len(chat_log), avg_lengths, timeline

    def show_chat_stats(self):
        if not MATPLOTLIB_AVAILABLE:
            messagebox.showerror("Feature Disabled", "Please install 'matplotlib' and 'numpy' to use this feature.")
            return
        for widget in self.right_content.winfo_children(): widget.destroy()
            
        user_data = self.all_users[self.current_selected_id]
        chat_log = self.db["chats"].get(self.current_selected_id, [])
        
        frame = ttk.Frame(self.right_content, style="Right.TFrame", padding=20); frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text=f"Statistics for {user_data['name']}", font=("Arial", 16, "bold"), background=self.right_panel_bg).pack(pady=(0, 20), anchor=tk.W)
        
        if not chat_log:
            ttk.Label(frame, text="No messages yet to analyze.", justify=tk.LEFT, background=self.right_panel_bg).pack(anchor=tk.W)
        else:
            # --- Generate REAL stats ---
            sender_counts, topics, total_messages, avg_lengths, timeline = self.analyze_chat_log(chat_log, "contact", user_data["name"])

            # --- Create Pie Chart ---
            labels = list(sender_counts.keys())
            sizes = list(sender_counts.values())
            
            fig, ax = plt.subplots(figsize=(4, 3)); 
            colors = ['#075E54', '#25D366']; 
            
            # Ensure we have labels, even for 0-size slices
            if not labels:
                 labels = ['Me', user_data['name']]
                 sizes = [0, 0]

            ax.pie(sizes, labels=labels, autopct='%1.1f%%', shadow=False, startangle=90, colors=colors, textprops={'color':"black", 'fontsize': 10})
            ax.axis('equal'); 
            ax.set_title('Message Breakdown', fontdict={'fontsize': 12, 'fontweight': 'bold'})
            fig.tight_layout()
            canvas = FigureCanvasTkAgg(fig, master=frame); canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.X, pady=10)

            # --- NEW: Create Timeline Chart ---
            if timeline:
                sorted_timeline = sorted(timeline.items())
                dates = [datetime.strptime(d[0], '%Y-%m-%d') for d in sorted_timeline]
                counts = [d[1] for d in sorted_timeline]
                
                fig_timeline, ax_timeline = plt.subplots(figsize=(5, 3))
                ax_timeline.plot(dates, counts, marker='o', linestyle='-', color=self.button_bg)
                ax_timeline.set_title("Message Timeline (Messages per Day)", fontdict={'fontsize': 12, 'fontweight': 'bold'})
                ax_timeline.set_ylabel("Messages", fontdict={'fontsize': 9})
                ax_timeline.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
                fig_timeline.autofmt_xdate(rotation=30)
                fig_timeline.tight_layout()
                canvas_timeline = FigureCanvasTkAgg(fig_timeline, master=frame)
                canvas_timeline.draw()
                canvas_timeline.get_tk_widget().pack(fill=tk.X, expand=True, pady=10)

            # --- Display Text Stats (with NEW Avg Length) ---
            stats_text = f"Total Messages Exchanged: {total_messages}\n"
            
            stats_text += "\nAverage Message Length (characters):\n"
            avg_lengths_mapped = {("Me" if s == "Me" else user_data["name"]): l for s, l in avg_lengths.items()}
            for sender, avg_len in avg_lengths_mapped.items():
                stats_text += f"- {sender}: {avg_len:.1f}\n"

            stats_text += "\nCommon Topics (Top 3):\n"
            if not topics:
                stats_text += "- No topics found."
            for topic, count in topics[:3]:
                stats_text += f"- '{topic}' ({count} mentions)\n"
            ttk.Label(frame, text=stats_text, justify=tk.LEFT, background=self.right_panel_bg, font=("Arial", 10)).pack(anchor=tk.W, pady=(10,0))

        def back_to_chat(): self.update_right_panel(self.current_selected_id, user_data)
        ttk.Button(frame, text="Back to Chat", command=back_to_chat).pack(pady=20, anchor=tk.W)

    def show_group_stats(self):
        if not MATPLOTLIB_AVAILABLE:
            messagebox.showerror("Feature Disabled", "Please install 'matplotlib' and 'numpy' to use this feature.")
            return
        for widget in self.right_content.winfo_children(): widget.destroy()
            
        user_data = self.all_users[self.current_selected_id]
        chat_log = self.db["chats"].get(self.current_selected_id, [])

        frame = ttk.Frame(self.right_content, style="Right.TFrame", padding=20); frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text=f"Statistics for {user_data['name']}", font=("Arial", 16, "bold"), background=self.right_panel_bg).pack(pady=(0, 20), anchor=tk.W)

        if not chat_log:
            ttk.Label(frame, text="No messages yet to analyze.", justify=tk.LEFT, background=self.right_panel_bg).pack(anchor=tk.W)
        else:
            # --- Generate REAL stats (with NEW avg_lengths and timeline) ---
            sender_counts, topics, total_messages, avg_lengths, timeline = self.analyze_chat_log(chat_log, "group")
            
            # --- Create Bar Chart ---
            members = list(sender_counts.keys())
            message_counts = list(sender_counts.values())
            
            if not members:
                members = ["No members"]
                message_counts = [0]
            
            fig, ax = plt.subplots(figsize=(5, 3.5))
            colors = ['#075E54', '#128C7E', '#25D366']; 
            ax.bar(members, message_counts, color=colors)
            ax.set_ylabel('Messages Sent', fontdict={'fontsize': 9})
            ax.set_title('Most Active Members', fontdict={'fontsize': 12, 'fontweight': 'bold'})
            ax.tick_params(axis='x', labelsize=9, rotation=15)
            ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
            fig.tight_layout()
            
            canvas = FigureCanvasTkAgg(fig, master=frame); canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, pady=10)

            # --- NEW: Create Timeline Chart ---
            if timeline:
                sorted_timeline = sorted(timeline.items())
                dates = [datetime.strptime(d[0], '%Y-%m-%d') for d in sorted_timeline]
                counts = [d[1] for d in sorted_timeline]
                
                fig_timeline, ax_timeline = plt.subplots(figsize=(5, 3))
                ax_timeline.plot(dates, counts, marker='o', linestyle='-', color=self.button_bg)
                ax_timeline.set_title("Message Timeline (Messages per Day)", fontdict={'fontsize': 12, 'fontweight': 'bold'})
                ax_timeline.set_ylabel("Messages", fontdict={'fontsize': 9})
                ax_timeline.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
                fig_timeline.autofmt_xdate(rotation=30)
                fig_timeline.tight_layout()
                canvas_timeline = FigureCanvasTkAgg(fig_timeline, master=frame)
                canvas_timeline.draw()
                canvas_timeline.get_tk_widget().pack(fill=tk.X, expand=True, pady=10)
            
            # --- Display Text Stats (with NEW Avg Length) ---
            stats_text = f"Total Messages Exchanged: {total_messages}\n"
            
            stats_text += "\nAverage Message Length (characters):\n"
            for sender, avg_len in avg_lengths.items():
                stats_text += f"- {sender}: {avg_len:.1f}\n"

            stats_text += "\nCommon Topics (Top 3):\n"
            if not topics:
                stats_text += "- No topics found."
            for topic, count in topics[:3]:
                stats_text += f"- '{topic}' ({count} mentions)\n"
            ttk.Label(frame, text=stats_text, justify=tk.LEFT, background=self.right_panel_bg, font=("Arial", 10)).pack(anchor=tk.W)
            
        def back_to_chat(): self.update_right_panel(self.current_selected_id, user_data)
        ttk.Button(frame, text="Back to Chat", command=back_to_chat).pack(pady=20, anchor=tk.W)

    # --- Calendar View ---
    
    def show_calendar_view(self):
        if not TKCALENDAR_AVAILABLE:
            messagebox.showerror("Feature Disabled", "Please install 'tkcalendar' to use this feature.")
            return
        for widget in self.right_content.winfo_children(): widget.destroy()
        
        self.header_label.config(text="Calendar")
        for widget in self.header_buttons_frame.winfo_children(): widget.destroy()

        cal_frame = ttk.Frame(self.right_content, style="Right.TFrame", padding=10)
        cal_frame.pack(side=tk.LEFT, fill=tk.Y, expand=True, pady=20)
        
        events_frame = ttk.Frame(self.right_content, style="Right.TFrame", padding=10)
        events_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        ttk.Label(cal_frame, text="Select a Date", font=("Arial", 14, "bold"), background=self.right_panel_bg).pack(pady=10)
        
        self.cal = Calendar(cal_frame, selectmode='day', font="Arial 10", borderwidth=1,
                            headersbackground="#075E54", headersforeground="white",
                            normalbackground="white", normalforeground="black",
                            weekendbackground="white", weekendforeground="black",
                            othermonthbackground="#f5f5f5", othermonthforeground="#aaa",
                            othermonthwebackground="#f5f5f5", othermonthweforeground="#aaa",
                            selectbackground="#00A884", selectforeground="white")
        self.cal.pack(pady=10, padx=10, fill="both", expand=True)
        
        ttk.Label(events_frame, text="Events on Selected Date", font=("Arial", 14, "bold"), background=self.right_panel_bg).pack(pady=10)
        
        self.event_list_frame = ttk.Frame(events_frame, style="Right.TFrame")
        self.event_list_frame.pack(fill=tk.BOTH, expand=True)

        # Bind selection event
        self.cal.bind("<<CalendarSelected>>", self.show_events_for_date)
        
        # Highlight dates with events
        self.highlight_event_dates()
        
        # Show events for today (default)
        self.show_events_for_date()

    def highlight_event_dates(self):
        """Finds all events and adds markers to the calendar."""
        self.cal.calevent_remove("all") # Clear old markers
        event_dates = {}
        for event in self.db["events"]:
            event_date = datetime.strptime(event["date"], '%Y-%m-%d').date()
            if event_date in event_dates:
                event_dates[event_date].append(event["title"])
            else:
                event_dates[event_date] = [event["title"]]
        
        for event_date, titles in event_dates.items():
            # Create a tag for each event date
            tag_name = f"event_{event_date.strftime('%Y%m%d')}"
            self.cal.calevent_create(event_date, "\n".join(titles), tags=tag_name)
            self.cal.tag_config(tag_name, background='#25D366', foreground='white')

    def show_events_for_date(self, event=None):
        for widget in self.event_list_frame.winfo_children():
            widget.destroy()
            
        selected_date_str = self.cal.get_date() # '11/4/25'
        
        # Convert from tkcalendar's format (e.g., 11/4/25) to YYYY-MM-DD
        try:
            date_obj = datetime.strptime(selected_date_str, '%m/%d/%y')
        except ValueError:
             try:
                date_obj = datetime.strptime(selected_date_str, '%Y-%m-%d')
             except ValueError:
                print(f"Error parsing date: {selected_date_str}. Defaulting to today.")
                date_obj = datetime.today()
        
        selected_date_formatted = date_obj.strftime('%Y-%m-%d')

        events_found = False
        for event_data in self.db["events"]:
            if event_data["date"] == selected_date_formatted:
                events_found = True
                event_frame = ttk.Frame(self.event_list_frame, style="Right.TFrame", relief="solid", borderwidth=1)
                event_frame.pack(fill=tk.X, pady=5, padx=5)
                
                title = event_data["title"]
                group_id = event_data.get("group_id")
                group_name = self.all_users.get(group_id, {}).get("name", "Unknown Group")
                
                ttk.Label(event_frame, text=title, font=("Arial", 11, "bold"), background=self.right_panel_bg).pack(anchor=tk.W, padx=5, pady=(5,0))
                ttk.Label(event_frame, text=f"For: {group_name}", background=self.right_panel_bg).pack(anchor=tk.W, padx=5)
                
                def delete_event_cmd(e_id=event_data["id"]):
                    self.delete_event(e_id)
                
                ttk.Button(event_frame, text="Delete", style="Small.TButton", command=delete_event_cmd).pack(side=tk.RIGHT, padx=5, pady=5)
                
        if not events_found:
            ttk.Label(self.event_list_frame, text="No events for this date.", font=("Arial", 10, "italic"), background=self.right_panel_bg).pack(pady=20)

    def delete_event(self, event_id):
        if not messagebox.askyesno("Delete Event", "Are you sure you want to delete this event?"):
            return
            
        event_to_remove = None
        for event_data in self.db["events"]:
            if event_data["id"] == event_id:
                event_to_remove = event_data
                break
        
        if event_to_remove:
            self.db["events"].remove(event_to_remove)
            self.save_data()
            
            # Refresh calendar view
            self.highlight_event_dates()
            self.show_events_for_date()
        else:
            messagebox.showerror("Error", "Could not find event to delete.")

# --- Main execution ---
if __name__ == "__main__":
    # Restore library checks for safety
    if not MATPLOTLIB_AVAILABLE or not TKCALENDAR_AVAILABLE:
        print("**************************************************")
        print("WARNING: Missing required libraries.")
        if not MATPLOTLIB_AVAILABLE:
            print("- Please install 'matplotlib' and 'numpy' for graphs.")
            print("  Command: pip install matplotlib numpy")
        if not TKCALENDAR_AVAILABLE:
            print("- Please install 'tkcalendar' for calendar features.")
            print("  Command: pip install tkcalendar")
        print("**************************************************")

    app = WhatsAppConceptApp()
    app.mainloop()

