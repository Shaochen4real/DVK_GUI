from PySide6.QtWidgets import (
    QMainWindow,QWidget,QVBoxLayout,# QTabWidget,
    QMessageBox,QFileDialog
)
from PySide6.QtCore import QSettings
from branding import application_icon
from menu_manager import MenuManager
from data_tab import DataTab
from config import LayoutConfig
import logging

logger=logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Main application window containing data view and sample selection tabs""" 
    def __init__(self):
        super().__init__()
        self.config=LayoutConfig()
        self.settings=QSettings("DVK", "DVK GUI")
        if not self.settings.allKeys():
            legacy = QSettings("ipRESET", "SpecimenViewer")
            for key in legacy.allKeys():
                self.settings.setValue(key, legacy.value(key))
        self.setWindowTitle(self.config.MAIN_WINDOW['title'])
        width, height = self.config.MAIN_WINDOW['size']
        # Qt reports available geometry in logical pixels. Leave room for the
        # window frame on small scaled displays. Saved geometry is restored below.
        screen = self.screen()
        if screen is not None:
            available = screen.availableGeometry()
            width = min(width, int(available.width() * .95))
            height = min(height, int(available.height() * .90))
        self.resize(width, height)

        self.setWindowIcon(application_icon())
        
        self.current_folder=""
        self.current_file=""

        self.resetclass=None
        self.batch_filters={}
        self.r1_file_path=None  
        self.r2_file_path=None  
        self.labf_file_path=None  
        self.menu_manager=MenuManager(self)
        self.menu_manager.create_menu_bar()
        self.statusBar().showMessage("Ready")
        central_widget=QWidget()
        self.setCentralWidget(central_widget)

        main_layout=QVBoxLayout(central_widget)
        main_layout.setContentsMargins(*self.config.MAIN_WINDOW['margins'])
        main_layout.setSpacing(self.config.MAIN_WINDOW['spacing'])

        self._create_top_bar()
        main_layout.addWidget(self.top_bar_widget)

        self.data_tab=DataTab(self)

        self.selection_tab=None
        # self.selection_tab=SelectionTab(self)
        # self.tab_widget.addTab(self.selection_tab,"Sample Selection")
        
        # Add data_tab directly to main layout (no tab widget)
        # main_layout.addWidget(self.tab_widget,1)
        main_layout.addWidget(self.data_tab,1)

        self.update_status_display()
        self.restore_settings()

    def update_status_display(self):
        """Update status display based on current data state"""
        if not self.current_folder and not self.current_file:
            self.data_tab.reset_controls()
        self._show_status("Ready")

    def _create_top_bar(self):

        from PySide6.QtWidgets import QWidget,QHBoxLayout
        
        self.top_bar_widget=QWidget()
        self.top_bar_widget.setMaximumHeight(0)  
        top_bar_layout=QHBoxLayout(self.top_bar_widget)
        top_bar_layout.setContentsMargins(0,0,0,0)

    def _show_status(self,message,timeout=4000):
        self.statusBar().showMessage(message,timeout)

    def show_error(self,message,exception=None):
        if exception:
            logger.exception(message,exc_info=exception)
        else:
            logger.error(message)
        QMessageBox.critical(self,"Error",message)
        self._show_status(message,5000)

    def restore_settings(self):
        geometry=self.settings.value("ui/geometry")
        if geometry:
            self.restoreGeometry(geometry)
        window_state=self.settings.value("ui/windowState")
        if window_state:
            self.restoreState(window_state)
        if hasattr(self,'data_tab'):
            self.data_tab.restore_state(self.settings)
        if getattr(self,'selection_tab',None):
            self.selection_tab.restore_state(self.settings)

    def save_settings(self):
        """Persist window geometry and child widget state"""
        self.settings.setValue("ui/geometry",self.saveGeometry())
        self.settings.setValue("ui/windowState",self.saveState())
        if hasattr(self,'data_tab'):
            self.data_tab.save_state(self.settings)
        if getattr(self,'selection_tab',None):
            self.selection_tab.save_state(self.settings)

    def closeEvent(self,event):
        """Ensure state is saved on exit"""
        from project_io import confirm_replace
        if not confirm_replace(self):
            event.ignore()
            return
        self.save_settings()
        super().closeEvent(event)

    def on_selection_changed(self,selected_items):

        pass

    def load_data(self):

        if hasattr(self,'menu_manager'):
            self.menu_manager.refresh_style_menu()

    def load_redo_data(self):
        if hasattr(self,'menu_manager'):
            self.menu_manager.refresh_style_menu()
    

    def _on_data_view(self):
        """Handle data view button click - show data in a dialog"""
        from data_view_dialog import DataViewDialog
        
        if not hasattr(self,'imported_data'):
            self.statusBar().showMessage("No data imported yet",3000)
            return

        dialog=DataViewDialog(self.imported_data,self.imported_file_path,self)
        dialog.exec()
    
    def _on_map_data(self):
        """Handle map data button click - open column mapping dialog"""
        from data_mapping_dialog import DataMappingDialog
        
        if not hasattr(self,'imported_data'):
            self.statusBar().showMessage("No data imported yet",3000)
            return

        dialog=DataMappingDialog(self.imported_data,self.data_tab.test_data_generator,self)
        if dialog.exec():
            self.statusBar().showMessage("Data mapped to test structure successfully",3000)
            # if self.selection_tab:
            #     self.selection_tab.populate_tree()
