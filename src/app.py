"""
DVK GUI Application Entry Point
"""
import sys
import os

if getattr(sys,'frozen',False):
    _base=sys._MEIPASS if hasattr(sys,'_MEIPASS') else os.path.dirname(sys.executable)
else:
    _base=os.path.dirname(os.path.abspath(__file__))

if _base not in sys.path:
    sys.path.insert(0,_base)


if getattr(sys,'frozen',False) or '__compiled__' in dir():
    import tempfile
    os.environ['MPLCONFIGDIR']=tempfile.gettempdir()

    _mpl_data=os.path.join(_base,'matplotlib','mpl-data')
    if os.path.exists(_mpl_data):
        os.environ['MATPLOTLIBDATA']=_mpl_data


def main():
    from PySide6.QtWidgets import QApplication
    from main_window import MainWindow
    from branding import application_icon
    from app_version import APP_VERSION
    from about_dialog import check_on_startup

    if sys.platform == "win32":
        # Match the Start menu and desktop shortcuts before Qt creates windows.
        from ctypes import oledll
        try:
            oledll.shell32.SetCurrentProcessExplicitAppUserModelID("PPML.DVK.GUI")
        except OSError:
            # A shell integration failure should not prevent data analysis.
            import logging
            logging.getLogger(__name__).warning("Could not set the Windows taskbar ID", exc_info=True)

    app=QApplication(sys.argv)
    app.setApplicationName("DVK GUI")
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("DVK")

    app.setWindowIcon(application_icon())
    window=MainWindow()
    window.show()
    check_on_startup(window)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
