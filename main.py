# -*- coding: utf-8 -*-

# Librairie standard
from pathlib import Path
from datetime import datetime
import tkinter
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from ttkbootstrap import Style
import ttkbootstrap as tb 
from PIL import Image, ImageTk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import os

# Modules internes
from machineskinetics import MachinesKinetics

# <-- AJOUT : convertisseur APT -> ISO
from apt2iso import convert_file




# Fonction sélection de fichier
def file_select(file_type, file_ext, label, update_calculate_button):
    """ Fonction de sélection de fichier """
    file = tkinter.filedialog.askopenfilename(title="Sélectionner un fichier", filetypes=[(file_type, file_ext)])
    if file:
        label.config(text=file)
        update_calculate_button()  # Met à jour l'état du bouton "Calculer"

# Fonction sélection de dossier
def folder_select(label):
    """ Fonction de sélection de dossier """
    folder = tkinter.filedialog.askdirectory(title="Sélectionner un dossier")
    if folder:
        label.config(text=folder)

# Fonction pour nom de fichier à la date et heure du jour
def get_datetime_string():
    """Retourne la date et l'heure sous la forme YYYY-MM-DD_HH-MM-SS"""
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")




# <-- AJOUT : traitement appelé par le bouton "Calculer"
def gcode_treatment(apt_source_file: str, output_folder: Path):
    """
    Traitement APT -> ISO.
    - apt_source_file: chemin du fichier APT source sélectionné (label_gcode)
    - output_folder: dossier de sortie (label_output / datetime)
    """
    try:
        if not apt_source_file:
            messagebox.showwarning("APT manquant", "Sélectionne un fichier APT source.")
            return

        output_folder.mkdir(parents=True, exist_ok=True)

        in_path = Path(apt_source_file)
        out_path = output_folder / (in_path.stem + ".nc")

        convert_file(str(in_path), str(out_path))

        messagebox.showinfo("Conversion terminée", f"ISO généré :\n{out_path}")

    except Exception as e:
        messagebox.showerror("Erreur conversion", str(e))













# Point d'entrée app
def main():
    """Point d'entrée de l'application"""



    # Charge les cinématiques
    MachinesKinetics.load_kinematics() 



    style = Style(theme="darkly") 

    # Création form avec nom & dimension
    form = style.master
    form.title("PP CATIA déco")
    form.state('zoomed')

    # Frame principale
    main_frame = tb.Frame(form, padding=20)
    main_frame.pack(expand=True, fill="both")

    # # Logo
    # logo_icon = Image.open("img/logo.png")  # Charge le logo
    # logo_icon = logo_icon.resize((32, 32))
    # logo_icon_tk = ImageTk.PhotoImage(logo_icon) # Conversion image en format Tkinter

    # # Appliquer l'icône à la fenêtre
    # form.iconphoto(True, logo_icon_tk)

    # Titre
    tb.Label(
        main_frame,
        text="PP CATIA déco",
        font=("Segoe UI", 30, "bold"),
        bootstyle="dark",
        foreground="white"
    ).grid(column=0, row=0, columnspan=1, pady=(0, 30))


    # Section APT
    tb.Label(main_frame, text="📂 Fichier APT Source :", font=("Segoe UI", 18)).grid(column=0, row=1, sticky="w", pady=5)
    label_gcode = tb.Label(main_frame, text="", width=50, bootstyle="secondary")
    label_gcode.grid(column=0, row=2, sticky="w")
    tb.Button(main_frame, text="Choisir", bootstyle="primary", command=lambda: file_select("Fichier APT Source", "*.aptsource", label_gcode, update_calculate_button)).grid(column=0, row=3, sticky="w", pady=5)

    # Section STL
    tb.Label(main_frame, text="📂 Fichier STL :", font=("Segoe UI", 18)).grid(column=1, row=1, sticky="w", padx=(40, 0), pady=5)
    label_stl = tb.Label(main_frame, text="", width=50, bootstyle="secondary")
    label_stl.grid(column=1, row=2, sticky="w", padx=(40, 0))
    tb.Button(main_frame, text="Choisir", bootstyle="primary", command=lambda: file_select("Fichier STL", "*.stl", label_stl, update_calculate_button)).grid(column=1, row=3, sticky="w", padx=(40, 0), pady=5)

    # Section dossier
    tb.Label(main_frame, text="📁 Dossier de sortie :", font=("Segoe UI", 18)).grid(column=0, row=4, sticky="w", pady=(20, 5))
    label_output = tb.Label(main_frame, text="C:\Temp", width=50, bootstyle="secondary")
    label_output.grid(column=0, row=5, sticky="w")
    tb.Button(main_frame, text="Choisir", bootstyle="primary", command=lambda: folder_select(label_output)).grid(column=0, row=6, sticky="w", pady=5)

    # Ligne vide
    tb.Label(main_frame, text="", font=("Segoe UI", 12)).grid(column=0, row=7, sticky="w", pady=(5, 60))

    # Section machine
    tb.Label(main_frame, text="🛁 Machine :", font=("Segoe UI", 18)).grid(column=0, row=8, sticky="w", pady=(20, 5))
    # Données fournies par le JSON
    machines_list = MachinesKinetics.get_machine_names()
    selected_machine = tk.StringVar(value=machines_list[0] if machines_list else "")
    machine_combo = tb.Combobox(
        main_frame,
        textvariable=selected_machine,
        values=machines_list,
        state="readonly",
        width=47,
        bootstyle="secondary"
    )
    machine_combo.grid(column=0, row=9, sticky="w", pady=(5, 60))



    # Section visualiser
    tb.Label(main_frame, text="🔍 Visualiser la configuration machine :", font=("Segoe UI", 18)).grid(column=1, row=8, sticky="w", padx=(40, 0), pady=(20, 5))
    visualize_button = tb.Button(main_frame, text="Visualiser", bootstyle="success", command=lambda: viewer_launch(
        label_gcode.cget("text"), 
        label_stl.cget("text")))
    visualize_button.grid(column=1, row=9, sticky="w", padx=(40, 0), pady=5)




    # Bonton pour voir 3D machine en STL???





    # Ligne vide
    tb.Label(main_frame, text="", font=("Segoe UI", 12)).grid(column=0, row=10, sticky="w", pady=(5, 60))

    # Section calculer
    # Fonction local pour désactiver les boutons tant que l'APT' n'est pas chargé
    def update_calculate_button():
        if label_gcode.cget("text"):  # Vérifier si un fichier APT est sélectionné
            calculate_button.config(state="normal")  # Activer le bouton "Calculer"
            visualize_button.config(state="normal")  # Activer le bouton "Visualiser"
        else:
            calculate_button.config(state="disabled")  # Désactiver le bouton "Calculer"
            visualize_button.config(state="disabled")  # Désactiver le bouton "Visualiser"

    tb.Label(main_frame, text="⚙️ Calcul :", font=("Segoe UI", 18)).grid(column=0, row=11, sticky="w", pady=(20, 5)) 
    calculate_button = tb.Button(main_frame, text="Calculer", bootstyle="success", command=lambda: gcode_treatment(
        label_gcode.cget("text"),
        Path(label_output.cget("text")) / get_datetime_string()))
    calculate_button.grid(column=0, row=12, sticky="w", pady=5)
    calculate_button.config(state="disabled")  # Désactiver au début

    # Section visualiser
    tb.Label(main_frame, text="🎥 Visualiser les trajectoires :", font=("Segoe UI", 18)).grid(column=1, row=11, sticky="w", padx=(40, 0), pady=(20, 5))
    visualize_button = tb.Button(main_frame, text="Visualiser", bootstyle="success", command=lambda: viewer_launch(
        label_gcode.cget("text"), 
        label_stl.cget("text")))
    visualize_button.grid(column=1, row=12, sticky="w", padx=(40, 0), pady=5)
    visualize_button.config(state="disabled")  # Désactiver au début



    form.mainloop()

if __name__ == "__main__":
    main()

    



    
    
