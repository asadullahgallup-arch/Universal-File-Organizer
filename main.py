from app.main_launcher import ApplicationHub
import customtkinter as ctk
from app.common.branding import configure_windows_app_identity

if __name__ == "__main__":
    configure_windows_app_identity()
    root = ctk.CTk()
    app = ApplicationHub(root)
    root.mainloop()
