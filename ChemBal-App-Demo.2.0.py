from customtkinter import *
from PIL import Image, ImageTk
import time
from chempy import balance_stoichiometry, Reaction
import re
import tkinter as tk
from tkinter import simpledialog, messagebox, Toplevel
import pygame


# Function to dynamically get the path to the sound file
def get_sound_path(sound_filename):
    # Get the directory of the current script
    base_dir = os.path.dirname(os.path.abspath(__file__))
    # Construct the full path to the sound file
    sound_path = os.path.join(base_dir, "Sound Effects", sound_filename)
    return sound_path

# Function to play the opening sound
def play_welcome_sound():
    pygame.mixer.init()
    # Get the path to the sound file dynamically
    sound_path = get_sound_path("Opening.mp3")
    # Load and play the welcome sound
    pygame.mixer.music.load(sound_path)
    pygame.mixer.music.play()

# Initialize the app
app = CTk()
app.geometry("600x725")
app.title("Chem-Bal")
set_appearance_mode("dark")
play_welcome_sound()


# Set of periodic elements
periodic_elements = set([
    "H", "He", "Li", "Be", "B", "C", "N", "O", "F", "Ne",
    "Na", "Mg", "Al", "Si", "P", "S", "Cl", "Ar", "K", "Ca",
    "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn",
    "Ga", "Ge", "As", "Se", "Br", "Kr", "Rb", "Sr", "Y", "Zr",
    "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd", "In", "Sn",
    "Sb", "Te", "I", "Xe", "Cs", "Ba", "La", "Ce", "Pr", "Nd",
    "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb",
    "Lu", "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg",
    "Tl", "Pb", "Bi", "Po", "At", "Rn", "Fr", "Ra", "Ac", "Th",
    "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm",
    "Md", "No", "Lr", "Rf", "Db", "Sg", "Bh", "Hs", "Mt", "Ds",
    "Rg", "Cn", "Nh", "Fl", "Mc", "Lv", "Ts", "Og"
])


REACTANTS = []
PRODUCTS = []
history_list = []
incognito_mode = False
Screen_Mode = False
SaveWork=False
file_path = None 

# Custom exception classes -> Balance stoichiometry does'nt handle unknown elements correctly. It crashes.
class InvalidReactantException(Exception):
    def __init__(self, message="Invalid element found in the reactants. Ensure all elements are valid chemical symbols."):
        super().__init__(message)

class InvalidProductsException(Exception):
    def __init__(self, message="Invalid element found in the products. Ensure all elements are valid chemical symbols."):
        super().__init__(message)

# Function to display the Periodic Table image in a pop-up window
def show_periodic_table():
    try:
        # Create a new top-level window
        popup = Toplevel(app)
        popup.title("Periodic Table")
        
        # Verify image exists in the working directory
        print("Current directory:", os.getcwd())
        
        # Dynamically determine the path to the periodic table image
        current_dir = os.path.dirname(os.path.abspath(__file__))  # Get the directory of the script
        img_path = os.path.join(current_dir, "Visuals", "Pop_Ups", "Periodic_Table_PU.jpg") 
        img = Image.open(img_path)  # Ensure this file exists
        
        print("Image loaded successfully.")
        
        # Resize the image to fit within the window
        max_width = 800  # Define a max width for resizing
        width, height = img.size
        aspect_ratio = width / height
        new_width = min(width, max_width)  # Use the smaller of the original width or max_width
        new_height = int(new_width / aspect_ratio)  # Maintain the aspect ratio
        
        img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)  # Updated resampling method
        img_tk = ImageTk.PhotoImage(img)
        
        print("Image converted to PhotoImage.")
        
        # Display the image in the popup window
        label = CTkLabel(popup, image=img_tk)
        label.image = img_tk  # Keep a reference to the image to prevent garbage collection
        label.pack(fill="both", expand=True)  # Make sure the label fills the window
    
    except Exception as e:
        print(f"Error: {e}")

        
# Function to play button click sound
def play_button_click_sound():
    pygame.mixer.init()
    # Get the path to the sound file dynamically
    sound_path = get_sound_path("ButtonClick.mp3")
    # Load and play the button click sound
    pygame.mixer.music.load(sound_path)
    pygame.mixer.music.play()

# Function to play error sound
def play_error_sound():
    pygame.mixer.init()
    # Get the path to the sound file dynamically
    sound_path = get_sound_path("Wrong.mp3")
    # Load and play the error sound
    pygame.mixer.music.load(sound_path)
    pygame.mixer.music.play()

def show_help():
    # Create a pop-up window
    help_window = CTkToplevel(app)
    help_window.title("Help")
    help_window.geometry("400x300")
    
    # Add instructions in the pop-up
    CTkLabel(help_window, text="How to Use the App", font=("Arial", 16)).pack(pady=10)
    CTkLabel(help_window, text=(
        "1. Click 'Show Periodic Table' to view the periodic table.\n"
        "2. Enter your chemical equation.\n"
        "3. Click 'Balance Equation' to see the balanced result.\n"
        "4. Use other features as needed from the menu.\n\n"
        "For further assistance, contact support."
    ), wraplength=350, justify="left").pack(pady=10)

#Subscript output (chem_eq)
def subscript(chemical_equation):
    subscript_map = {'0': '\u2080', '1': '\u2081', '2': '\u2082', '3': '\u2083', '4': '\u2084', 
                     '5': '\u2085', '6': '\u2086', '7': '\u2087', '8': '\u2088', '9': '\u2089'}
   
    def apply_subscripts(term):
        result = ''
        isSub=False
        for i, char in enumerate(term):
            if char.isdigit() and (i == 0 or not term[i - 1].isalpha()):
                if (char.isdigit()==True and isSub==True):
                    result += subscript_map[char]
                else:
                    result += char
            elif char in subscript_map:
                result += subscript_map[char]
                isSub=True
            else:
                if char == "-":
                    char = "\u27F6"  # realistic arrow symbol
                if char == ">":
                    char = ""
                result += char
                isSub=False
        return result
    
    terms = chemical_equation.split()
    subscripted_terms = [apply_subscripts(term) for term in terms]
    return ' '.join(subscripted_terms)


def CreateFile(Equation, path=None):
    # Set default path to Documents if no path is provided
    if not path:
        path = os.path.join(os.path.expanduser("~"), "Documents", "Balanced_Equation_by_ChemBal.txt")
        messagebox.showinfo("Error!", f"Couldn't get desired location from input. Your work will be saved in:\n{path}")
    try:

        # Ensure directory exists (not usually needed for Documents, but good practice)
        directory = os.path.dirname(path)
        if not os.path.exists(directory):
            os.makedirs(directory)

        with open(path, "a") as f:  # Using append mode to avoid overwriting
            f.write(str(Equation) + "\n")
        
        # Confirm successful save with full path info
        messagebox.showinfo("Success", f"Equation saved successfully at:\n{path}")

    except PermissionError:
        messagebox.showerror("Error", "Permission denied. Unable to save file.")
    except IOError as e:
        messagebox.showerror("Error", f"An error occurred: {e}")


def toggle_incognito():
    play_button_click_sound()
    global incognito_mode
    incognito_mode = incognito_switch.get()
    if incognito_mode:
        history_textbox.delete("1.0", END)

def toggle_mode():
    play_button_click_sound()
    global Screen_Mode
    Screen_Mode = screen_mode_switch.get()  # Get the state of the switch
    if Screen_Mode:
        set_appearance_mode("light")  # Switch to light mode
    else:
        set_appearance_mode("dark")  # Switch to dark mode

def add_to_history(entry, result):
    if not incognito_mode:
        formatted_entry = subscript(entry)
        formatted_result = subscript(result)
        history_list.append(f"{len(history_list) + 1}. Input {{ {formatted_entry} }} | Output {{ {formatted_result} }}")
        history_textbox.delete("1.0", END)
        for line in history_list:
            history_textbox.insert(END, f"{line}\n")

def clear_history():
    #State set back to normal to clear
    history_textbox.configure(state="normal")
    play_button_click_sound()
    global history_list
    history_list = []
    history_textbox.delete("1.0", END)
    disable_boxes()

def parse_compounds(compounds, num_of_compounds, is_product=False):
    """
    Validates and parses chemical compounds, ensuring they contain only recognized elements.
    Strips leading coefficients and checks each element against a periodic table set.
    """
    temp_compounds = compounds.copy()  # Copy to avoid modifying original if validation fails
    compounds.clear()  # Clear to repopulate only if all compounds are valid

    for r in range(num_of_compounds):
        compound = temp_compounds[r]
        
        # Strip any leading numeric coefficients
        compound = re.sub(r"^\d+", "", compound)

        element = ""  # Holds the current element symbol
        count = 0  # Tracks length of element symbol
        i = 0  # Position in compound string
        valid_input = True  # Flag to check if all elements are valid

        while i < len(compound):
            if compound[i].isalpha():  # Element name
                if compound[i].isupper():  # New element (uppercase letter)
                    # Check validity of previous element if count == 1
                    if count == 1 and element not in periodic_elements:
                        valid_input = False
                        break
                    
                    element = compound[i]
                    count = 1  # Reset count for new element

                    # If two-letter element, check next character
                    if i + 1 < len(compound) and compound[i + 1].islower():
                        element += compound[i + 1]
                        i += 1  # Move past second character

                elif compound[i].islower():
                    element += compound[i]  # Append lowercase letter
                    count += 1

                # Element symbol length check and validity
                if count > 2 or element not in periodic_elements:
                    valid_input = False
                    break

            elif not compound[i].isalnum():
                valid_input = False
                break

            i += 1  # Move to next character in compound

        # Add compound if valid; otherwise, revert compounds list and raise exception
        if valid_input and count <= 2 and element in periodic_elements:
            compounds.append(compound)
        else:
            compounds.clear()
            compounds.extend(temp_compounds)
            if is_product:
                raise InvalidProductsException(f"Invalid product element found: {element}")
            else:
                raise InvalidReactantException(f"Invalid reactant element found: {element}")


def get_user_input():
    global REACTANTS, PRODUCTS
    REACTANTS, PRODUCTS = [], []
    compound = ""
    equation = input_entry.get().strip()
    is_product = False

    for i in range(len(equation)):
        if equation[i] not in "+=":
            compound += equation[i]
        if equation[i] == "+":
            (PRODUCTS if is_product else REACTANTS).append(compound.strip())
            compound = ""
        elif equation[i] == "=":
            REACTANTS.append(compound.strip())
            compound = ""
            is_product = True
    if compound:
        PRODUCTS.append(compound.strip())

def Check():
    global SaveWork, file_path
    # Update SaveWork based on CheckBox state
    SaveWork = bool(CheckBox.get())
    if SaveWork:       
        if 'balanced_equation' in globals():
            if not file_path:
                file_path = filedialog.asksaveasfilename(title="Save File",defaultextension=".txt",filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],)

            else:
                CreateFile(balanced_equation, file_path)
        else:
            messagebox.showerror("Note:", "You should start by balancing an equation first to start saving your balanced equations.")
  
#Avoid repeating code
def disable_boxes():
    #Disable to disallow editing in the output box after display
    output_text.configure(state="disabled")
    #Disable to disallow editing in the history box after display
    history_textbox.configure(state="disabled")

def balance_equation():
    #States initially set to normal
    output_text.configure(state="normal")
    history_textbox.configure(state="normal")

    if not input_entry.get().strip():
        play_error_sound()
        status_label.configure(text="Status: Enter equation to balance", text_color="red")
        output_text.delete(1.0, END)
        output_text.insert(END, "Please enter an equation to balance.")
        disable_boxes()
        return
    get_user_input()
    play_button_click_sound()

    
    
    try:
        parse_compounds(REACTANTS, len(REACTANTS))
        parse_compounds(PRODUCTS, len(PRODUCTS), is_product=True)
        
        status_label.configure(text="Status: Processing input...", text_color="blue")
        progress_bar.place(relx=0.5, rely=status_label.winfo_y() / app.winfo_height() + 0.04, anchor="center")
        progress_bar.set(0)

        for i in range(101):
            progress_bar.set(i / 100)
            app.update_idletasks()
            time.sleep(0.01)

        equation = balance_stoichiometry(REACTANTS, PRODUCTS)
        global balanced_equation
        balanced_equation = Reaction(*equation)
        # Display balanced equation and update status
        status_label.configure(text="Status: Balanced successfully", text_color="green")
        #output_text.delete(1.0, END)
        balanced_equation_str = subscript(str(balanced_equation))
        output_text.delete(1.0, END)
        output_text.insert(END, f"Balanced Equation: {balanced_equation_str}")
        
        add_to_history(input_entry.get().strip(), str(balanced_equation))
        Check()
        

        
        disable_boxes()
        
        if toggle_incognito():
            # Clear the input field after adding to history
            input_entry.delete(0, "end")
        


    except InvalidReactantException as iR_e:
        play_error_sound()  # Play the error sound
        status_label.configure(text="Status: Error", text_color="red")
        output_text.delete(1.0, END)
        output_text.insert(END, f"Error: {iR_e}")
        add_to_history(input_entry.get().strip(), "Invalid reactant element")
        disable_boxes()
    except InvalidProductsException as iP_e:
        play_error_sound()  # Play the error sound
        status_label.configure(text="Status: Error", text_color="red")
        output_text.delete(1.0, END)
        output_text.insert(END, f"Error: {iP_e}")
        add_to_history(input_entry.get().strip(), "Invalid product element")
        disable_boxes()
    except ValueError as e:
        play_error_sound()  # Play the error sound
        status_label.configure(text="Status: Error balancing equation", text_color="red")
        output_text.delete(1.0, END)
        output_text.insert(END, f"Error: Could not balance equation. {e}")
        add_to_history(input_entry.get().strip(), "Invalid input")
        disable_boxes()
    finally:
        progress_bar.place_forget()
        disable_boxes()

def reset_fields():
    #State set back to normal to clear
    output_text.configure(state="normal")
    play_button_click_sound()
    """Clears all input, status, and output fields."""
    input_entry.delete(0, END)
    status_label.configure(text="Status: Awaiting input", text_color="blue")
    output_text.delete(1.0, END)
    progress_bar.place_forget()
    disable_boxes()

def close_app():
    play_button_click_sound()
    app.destroy()

# UI Elements
# Create a frame to hold both the switch and the label
top_frame = CTkFrame(app)
top_frame.pack(fill="x", pady=10)  # Fill horizontally to align properly

# Configure columns for proper alignment
top_frame.grid_columnconfigure(0, weight=0)  # Left-aligned switch
top_frame.grid_columnconfigure(1, weight=1, uniform="equal")  # Centered label
top_frame.grid_columnconfigure(2, weight=0)  # Right-aligned help icon

# Place the screen mode switch on the far left
screen_mode_switch = CTkSwitch(top_frame, text="Screen Mode", command=toggle_mode)
screen_mode_switch.grid(row=0, column=0, sticky="w", padx=(10, 5))  # Align to the left

# Place the header label in the center of the frame
header_label = CTkLabel(top_frame, text="Chem-Bal", font=("Arial", 24, "bold"))
header_label.grid(row=0, column=1, sticky="n", padx=(10, 98))  # Centered within the middle column

# Dynamically determine the path to the help icon
current_dir = os.path.dirname(os.path.abspath(__file__))  # Get the directory of the script
help_icon_path = os.path.join(current_dir, "Visuals", "Icons", "Help_Icon.png")  # Relative path
help_icon = Image.open(help_icon_path).resize((30, 30))  # Resize the icon
help_icon_tk = ImageTk.PhotoImage(help_icon)

# Create Clickable Help Icon and align it to the far right
help_icon_label = CTkLabel(top_frame, image=help_icon_tk, text="")
help_icon_label.grid(row=0, column=2, sticky="e", padx=(5, 10))  # Align to the right

# Bind Click Event to the Icon
help_icon_label.bind("<Button-1>", lambda event: show_help())




# Create a frame to hold both widgets side by side
frame = CTkFrame(app)
frame.pack(pady=10)

# Input entry on the left
input_entry = CTkEntry(frame, width=400, placeholder_text="Example: H + O = H2O")
input_entry.grid(row=0, column=0, padx=(0, 10))  # Add some padding to the right

# Checkbox on the right
CheckBox = CTkCheckBox(frame, text=": Save", command=Check)
CheckBox.grid(row=0, column=1)

status_label = CTkLabel(app, text="Status: Awaiting input", text_color="blue", font=("Arial", 14))
status_label.pack(pady=10)

progress_bar = CTkProgressBar(app, width=300)
progress_bar.set(0)

# Create a button to show the Periodic Table in a pop-up window
periodic_table_button = CTkButton(app, text="Show Periodic Table", compound = "right", command=show_periodic_table)
periodic_table_button.pack(pady=10)

# Create a button to balance the equation
balance_button = CTkButton(app, text="Balance Equation", compound="left", command=balance_equation)
balance_button.pack(pady=10)

output_text = CTkTextbox(app, width=400, height=80)
output_text.pack(pady=10)

reset_button = CTkButton(app, text="Reset", command=reset_fields)
reset_button.pack(pady=5)



# Incognito mode toggle
incognito_switch = CTkSwitch(app, text="Incognito", command=toggle_incognito)
incognito_switch.pack(pady=5)

# History section
history_label = CTkLabel(app, text="History", font=("Arial", 14, "bold"))
history_label.pack(pady=5)
history_textbox = CTkTextbox(app, width=400, height=150)
history_textbox.pack(pady=5)

clear_history_button = CTkButton(app, text="Clear History", command=clear_history)
clear_history_button.pack(pady=5)

close_button = CTkButton(app, text="Close", command=close_app,)
close_button.pack(pady=5)

app.mainloop()
