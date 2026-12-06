import math
from numbers import Number

from PySide6.QtWidgets import (
    QMenuBar,QFileDialog,QMessageBox,QMenu
)
from PySide6.QtGui import QAction
from PySide6.QtCore import Qt
from color_picker import PlotObjectListDialog,PlotObjectStyleDialog
import pandas as pd
from reset_metrics import is_finite_real, slope_ratio, twice_sigma


def _export_value(value):
    if value is None or pd.isna(value):
        return ''
    if isinstance(value, Number) and not is_finite_real(value):
        return ''
    return value


class ExportTemperatureManager:

    EXPORT_COLUMNS=[
        ('specimen','specimen_name'),
        ('lower temperature','lowerTemp'),
        ('upper temperature','upperTemp'),
    ]
    
    def __init__(self,resetclass):

        self.resetclass=resetclass
    
    def collect_temperature_data(self) -> pd.DataFrame:

        rows=[]

        site_names=self.resetclass.siteslist()
        
        for site_name in site_names:
            try:

                specimen=self.resetclass[site_name][site_name]
            except (KeyError,TypeError):
                continue
            
            if specimen is None:
                continue

            row={}
            for header,attr in self.EXPORT_COLUMNS:
                value=getattr(specimen,attr,None)

                row[header]=_export_value(value)
            
            rows.append(row)

        column_headers=[col[0] for col in self.EXPORT_COLUMNS]
        df=pd.DataFrame(rows,columns=column_headers)
        
        return df
    
    def export_to_xlsx(self,file_path: str,data: pd.DataFrame) -> None:

        data.to_excel(file_path,index=False)
    
    def export_to_csv(self,file_path: str,data: pd.DataFrame) -> None:

        data.to_csv(file_path,index=False,encoding='utf-8')
    
    def export_to_txt(self,file_path: str,data: pd.DataFrame) -> None:

        data.to_csv(file_path,sep='\t',index=False,encoding='utf-8')


class TemperatureLoader:


    REQUIRED_COLUMNS=['specimen','lower temperature','upper temperature']
    
    def __init__(self,resetclass):

        self.resetclass=resetclass
        self.failures=[]
    
    def load_from_file(self,file_path: str) -> pd.DataFrame:


        file_path_lower=file_path.lower()
        # Preserve identifiers such as "001" and "NA" across round trips.
        options=dict(dtype={'specimen': str},keep_default_na=False)
        
        try:
            if file_path_lower.endswith('.xlsx') or file_path_lower.endswith('.xls'):

                df=pd.read_excel(file_path,**options)
            elif file_path_lower.endswith('.csv'):

                df=pd.read_csv(file_path,encoding='utf-8',**options)
            elif file_path_lower.endswith('.txt'):

                df=pd.read_csv(file_path,sep='\t',encoding='utf-8',**options)
            else:

                raise ValueError(
                    f"Unsupported file format. Expected .xlsx,.csv,or .txt"
                )
        except pd.errors.EmptyDataError:
            raise ValueError("File is empty")
        except UnicodeDecodeError:
            raise ValueError("File encoding error. Expected UTF-8 encoding.")
        
        missing_columns=[]
        for col in self.REQUIRED_COLUMNS:
            if col not in df.columns:
                missing_columns.append(col)
        
        if missing_columns:
            raise ValueError(
                f"Invalid file format. Missing required columns: {','.join(missing_columns)}. "
                f"Expected columns: {','.join(self.REQUIRED_COLUMNS)}"
            )

        for col in ['lower temperature','upper temperature']:
            df[col]=pd.to_numeric(df[col],errors='coerce')
        
        return df
    
    def apply_temperatures(self,data: pd.DataFrame) -> int:
        """Count committed rows and retain a diagnostic for every skipped row."""
        self.failures.clear()
        updated_count=0
        sites={}
        for site in self.resetclass.siteslist():
            sites.setdefault(str(site),[]).append(site)

        rows=data[self.REQUIRED_COLUMNS].itertuples(index=False,name=None)
        for line,(name,lower,upper) in enumerate(rows,start=2):
            try:
                matches=sites.get(str(name),[])
                if pd.isna(name) or not str(name).strip() or len(matches)!=1:
                    raise ValueError("Missing, unknown or ambiguous specimen")
                specimen_name=matches[0]
                specimen=self.resetclass[specimen_name][specimen_name]
                lower,upper=float(lower),float(upper)
                if not (math.isfinite(lower) and math.isfinite(upper) and lower < upper):
                    raise ValueError("Expected finite temperatures with lower < upper")
                steps=getattr(specimen,'alltemps',None)
                if steps is not None and (lower not in steps or upper not in steps):
                    raise ValueError("Both temperatures must match measured steps")
                # REchange_temp commits the bounds and derived values together.
                if specimen.REchange_temp(lower,upper) is False:
                    raise ValueError("Fit failed")
            except Exception as exc:
                self.failures.append(f"Row {line} ({name}): {exc}")
            else:
                updated_count+=1
        
        return updated_count


class ExportManager:


    EXPORT_COLUMNS=[
        ('specimen','specimen_name'),
        ('lower temperature','lowerTemp'),
        ('upper temperature','upperTemp'),
        ('B_reset (μT)','B_reset'),
        ('error (μT)','B_resetsigma_2x'),
        ('Round 1 MAD','R1mad_free'),
        ('Round 1 DANG','R1dang'),
        ('Round 2 MAD','R2mad_free'),
        ('Round 2 DANG','R2dang'),
        ('n','n'),
        ('f','f'),
        ('f_vds','fvds'),
        ('FRAC','frac'),
        ('g','g'),
        ('GAP_max','gap_max'),
        ('q','q'),
        ("k'",'k_prime'),
        ('SCAT','scat'),
        ('β','beta'),
        ('Slop','kbanc'),
        ('HTslop','addk'),
        ('Slop/HTslop','k_addk_ratio'),
    ]
    
    def __init__(self,resetclass):

        self.resetclass=resetclass
    
    def collect_export_data(self) -> pd.DataFrame:

        rows=[]

        site_names=self.resetclass.siteslist()
        
        for site_name in site_names:
            try:
                specimen=self.resetclass[site_name][site_name]
            except (KeyError,TypeError):
                continue
            
            if specimen is None:
                continue
            
            row={}
            for header,attr in self.EXPORT_COLUMNS:
                if attr == 'k_addk_ratio':
                    value = slope_ratio(getattr(specimen, 'kbanc', None),
                                        getattr(specimen, 'addk', None))
                elif attr == 'B_resetsigma_2x':
                    value = twice_sigma(getattr(specimen, 'B_resetsigma', None))
                else:
                    value=getattr(specimen,attr,None)

                row[header]=_export_value(value)
            
            rows.append(row)
        
        column_headers=[col[0] for col in self.EXPORT_COLUMNS]
        df=pd.DataFrame(rows,columns=column_headers)
        
        return df
    
    def export_to_xlsx(self,file_path: str,data: pd.DataFrame) -> None:

        data.to_excel(file_path,index=False)
    
    def export_to_csv(self,file_path: str,data: pd.DataFrame) -> None:

        data.to_csv(file_path,index=False,encoding='utf-8')
    
    def export_to_txt(self,file_path: str,data: pd.DataFrame) -> None:
        data.to_csv(file_path,sep='\t',index=False,encoding='utf-8')


class MenuManager:
    
    def __init__(self,main_window):
        self.main_window=main_window
        self.style_menu=None
        self.data_view_r1_action=None
        self.data_view_r2_action=None
        self.data_view_labf_action=None

    def create_menu_bar(self):
        from config import LayoutConfig
        
        menubar=self.main_window.menuBar()
        
        menubar.setStyleSheet(LayoutConfig.get_menu_bar_style())
        
        self.create_file_menu(menubar)
        analysis = menubar.addMenu("Analysis")
        analysis.addAction("Temperature Search and Stability Map...", self.open_temperature_search)
        analysis.addAction("Batch Filter...", self.open_batch_filter)
        self.create_style_menu(menubar)
        self.create_export_menu(menubar) 
        self.create_about_menu(menubar)
    
    def open_temperature_search(self):
        from temperature_dialog import show_temperature_search
        self.main_window.data_tab.flush_pending_range()
        show_temperature_search(self.main_window)

    def open_batch_filter(self):
        from batch_filter import BatchFilterDialog
        if not self._has_data_loaded():
            QMessageBox.information(self.main_window, "Batch Filter", "Read data or open a project first.")
            return
        self.main_window.data_tab.flush_pending_range()
        dialog = BatchFilterDialog(self.main_window)
        dialog.exec()
        dialog.deleteLater()

    def create_export_menu(self,menubar):

        export_menu=menubar.addMenu("Export Data")

        export_action=QAction("Export Data...",self.main_window)
        export_action.triggered.connect(self.open_export_dialog)
        export_menu.addAction(export_action)

        export_temp_action=QAction("Export Temperature...",self.main_window)
        export_temp_action.triggered.connect(self.open_export_temperature_dialog)
        export_menu.addAction(export_temp_action)
    
    def _has_data_loaded(self):


        if not hasattr(self.main_window,'resetclass') or self.main_window.resetclass is None:
            return False

        try:
            specimen_list=self.main_window.resetclass.siteslist()
            return specimen_list is not None and len(specimen_list) > 0
        except Exception:
            return False
    
    def open_export_dialog(self):

        if not self._has_data_loaded():
            QMessageBox.warning(
                self.main_window,
                "No Data",
                "No data is loaded. Please load data before exporting."
            )
            return
        
        file_path,selected_filter=QFileDialog.getSaveFileName(
            self.main_window,
            "Export Data",
            "",
            "Excel Files (*.xlsx);;CSV Files (*.csv);;Tab-Delimited Text (*.txt)"
        )
        
        if not file_path:
            return
        
        self._perform_export(file_path,selected_filter)
    
    def open_export_temperature_dialog(self):

        if not self._has_data_loaded():
            QMessageBox.warning(
                self.main_window,
                "No Data",
                "No data is loaded. Please load data before exporting."
            )
            return
        
        file_path,selected_filter=QFileDialog.getSaveFileName(
            self.main_window,
            "Export Temperature",
            "",
            "Excel Files (*.xlsx);;CSV Files (*.csv);;Tab-Delimited Text (*.txt)"
        )

        if not file_path:
            return

        self._perform_temperature_export(file_path,selected_filter)
    
    def _perform_export(self,file_path,selected_filter):

        try:
            export_manager=ExportManager(self.main_window.resetclass)
            data=export_manager.collect_export_data()
            
            if file_path.endswith('.xlsx') or 'xlsx' in selected_filter:
                export_manager.export_to_xlsx(file_path,data)
            elif file_path.endswith('.csv') or 'csv' in selected_filter:
                export_manager.export_to_csv(file_path,data)
            elif file_path.endswith('.txt') or 'txt' in selected_filter:
                export_manager.export_to_txt(file_path,data)
            else:
                if not file_path.endswith(('.xlsx','.csv','.txt')):
                    file_path += '.xlsx'
                export_manager.export_to_xlsx(file_path,data)

            self.main_window.statusBar().showMessage(
                f"Data exported successfully to {file_path}",5000
            )
            
        except PermissionError:
            QMessageBox.critical(
                self.main_window,
                "Export Error",
                f"Permission denied. Cannot write to {file_path}"
            )
        except IOError as e:
            QMessageBox.critical(
                self.main_window,
                "Export Error",
                f"Failed to write file: {str(e)}"
            )
        except Exception as e:
            QMessageBox.critical(
                self.main_window,
                "Export Error",
                f"An unexpected error occurred: {str(e)}"
            )
    
    def _perform_temperature_export(self,file_path,selected_filter):

        try:
            export_manager=ExportTemperatureManager(self.main_window.resetclass)
            data=export_manager.collect_temperature_data()
            
            if file_path.endswith('.xlsx') or 'xlsx' in selected_filter:
                export_manager.export_to_xlsx(file_path,data)
            elif file_path.endswith('.csv') or 'csv' in selected_filter:
                export_manager.export_to_csv(file_path,data)
            elif file_path.endswith('.txt') or 'txt' in selected_filter:
                export_manager.export_to_txt(file_path,data)
            else:
                if not file_path.endswith(('.xlsx','.csv','.txt')):
                    file_path += '.xlsx'
                export_manager.export_to_xlsx(file_path,data)

            self.main_window.statusBar().showMessage(
                f"Temperature data exported successfully to {file_path}",5000
            )
            
        except PermissionError:
            QMessageBox.critical(
                self.main_window,
                "Export Error",
                f"Permission denied. Cannot write to {file_path}"
            )
        except IOError as e:
            QMessageBox.critical(
                self.main_window,
                "Export Error",
                f"Failed to write file: {str(e)}"
            )
        except Exception as e:
            QMessageBox.critical(
                self.main_window,
                "Export Error",
                f"An unexpected error occurred: {str(e)}"
            )

    def create_file_menu(self,menubar):

        file_menu=menubar.addMenu("File")
        from project_io import open_project, save_project
        for label, shortcut, callback in (
            ("Open Project...", "Ctrl+O", lambda: open_project(self.main_window)),
            ("Save Project", "Ctrl+S", lambda: save_project(self.main_window)),
            ("Save Project As...", "Ctrl+Shift+S", lambda: save_project(self.main_window, save_as=True)),
        ):
            action = file_menu.addAction(label)
            action.setShortcut(shortcut)
            action.triggered.connect(callback)
        file_menu.addSeparator()
        
        read_data_action=QAction("Read Data",self.main_window)
        read_data_action.triggered.connect(self.open_read_data_dialog)
        file_menu.addAction(read_data_action)
        
        data_view_menu=QMenu("Data View",self.main_window)
        
        self.data_view_r1_action=QAction("Round 1 file",self.main_window)
        self.data_view_r1_action.triggered.connect(lambda: self.open_data_view_dialog('r1'))
        self.data_view_r1_action.setEnabled(False)  
        data_view_menu.addAction(self.data_view_r1_action)
        
        self.data_view_r2_action=QAction("Round 2 file",self.main_window)
        self.data_view_r2_action.triggered.connect(lambda: self.open_data_view_dialog('r2'))
        self.data_view_r2_action.setEnabled(False)  
        data_view_menu.addAction(self.data_view_r2_action)

        self.data_view_labf_action=QAction("Lab field",self.main_window)
        self.data_view_labf_action.triggered.connect(lambda: self.open_data_view_dialog('labf'))
        self.data_view_labf_action.setEnabled(False)  
        data_view_menu.addAction(self.data_view_labf_action)
        
        file_menu.addMenu(data_view_menu)
        
        file_menu.addSeparator()

        load_temp_action=QAction("Load Temperature",self.main_window)
        load_temp_action.triggered.connect(self.load_temperature_file)
        file_menu.addAction(load_temp_action)

    def create_style_menu(self,menubar):
        self.style_menu=menubar.addMenu("Style")
        
        self.style_menu.aboutToShow.connect(self.update_plot_menu_items)
        
        self.update_plot_menu_items()

    def update_plot_menu_items(self):
        self.style_menu.clear()
        tab = getattr(self.main_window, "data_tab", None)
        if tab is None:
            self.style_menu.addAction("No plots available").setEnabled(False)
            return

        groups = (
            ("Rresetplot", ("Rresetplot",)),
            ("R1R2MTchange", ("R1R2MTchange",)),
            ("Zijderveld plots", ("R1zplot", "R2zplot")),
            ("Equal area plots", ("R1eqplot", "R2eqplot")),
        )
        for label, titles in groups:
            info = {"title": titles[0], "label": label,
                    "indices": tuple(tab.plot_titles.index(title) for title in titles)}
            action = self.style_menu.addAction(label)
            action.triggered.connect(lambda checked=False, group=info: self.open_plot_style_dialog(group))

    def open_global_style_dialog(self):
        try:
            global_object_info={
                'type': 'global',
                'object': None,
                'label': 'All Plots',
                'index': -1
            }
            
            style_dialog=PlotObjectStyleDialog(
                self.main_window,
                global_object_info,
                self.on_global_style_changed
            )
            style_dialog.setWindowTitle("Global Style Settings - Apply to All Plots")
            style_dialog.exec()
        except Exception as e:
            QMessageBox.warning(
                self.main_window,
                "Error",
                f"Could not open global style dialog. Error: {str(e)}"
            )

    def open_plot_style_dialog(self,plot_info):

        from color_picker import PlotStyleConfigDialog
        
        try:
            current_style=None
            if hasattr(self.main_window,'data_tab') and self.main_window.data_tab is not None:
                plot_title=plot_info.get('title','')
                if hasattr(self.main_window.data_tab,'plot_styles'):
                    current_style=self.main_window.data_tab.plot_styles.get(plot_title,None)
            
            dialog=PlotStyleConfigDialog(
                self.main_window,
                plot_info,
                self.on_plot_style_changed,
                current_style=current_style
            )
            dialog.exec()
        except Exception as e:
            QMessageBox.warning(
                self.main_window,
                "Error",
                f"Could not open plot style dialog. Error: {str(e)}"
            )
    
    def on_plot_style_changed(self,plot_info,style):

        try:
            if hasattr(self.main_window,'data_tab') and self.main_window.data_tab is not None:
                for index in plot_info['indices']:
                    self.main_window.data_tab.apply_plot_style(index, style)
        except Exception as e:
            QMessageBox.warning(
                self.main_window,
                "Error",
                f"Could not apply plot style. Error: {str(e)}"
            )

    def on_global_style_changed(self,object_info,style):
        try:
            if (hasattr(self.main_window,'data_tab') and 
                self.main_window.data_tab is not None and
                hasattr(self.main_window.data_tab,'canvases')):
                
                canvases=getattr(self.main_window.data_tab,'canvases',[])
                applied_count=0
                
                for i,canvas in enumerate(canvases):
                    if canvas is not None:
                        try:
   
                            lines=canvas.ax.get_lines()
                            
                            for line in lines:
                     
                                if 'color' in style:
                                    line.set_color(style['color'])
                                if 'linestyle' in style:
                                    line.set_linestyle(style['linestyle'])
                                if 'linewidth' in style:
                                    line.set_linewidth(style['linewidth'])
                                if 'alpha' in style:
                                    line.set_alpha(style['alpha'])
                                if 'marker' in style:
                                    line.set_marker(style['marker'])
                                if 'markersize' in style:
                                    line.set_markersize(style['markersize'])
                                if 'markerfacecolor' in style:
                                    line.set_markerfacecolor(style['markerfacecolor'])
                                if 'markeredgecolor' in style:
                                    line.set_markeredgecolor(style['markeredgecolor'])
                                if 'markeredgewidth' in style:
                                    line.set_markeredgewidth(style['markeredgewidth'])

                            collections=canvas.ax.collections
                            
                            for collection in collections:
                                if 'color' in style:
                                    collection.set_facecolors(style['color'])
                                if 'alpha' in style:
                                    collection.set_alpha(style['alpha'])

                            texts=canvas.ax.texts
                            
                            for text in texts:
                                if 'color' in style:
                                    text.set_color(style['color'])
                                if 'alpha' in style:
                                    text.set_alpha(style['alpha'])

                            canvas.draw()
                            applied_count += 1
                            
                        except Exception as e:

                            continue

                QMessageBox.information(
                    self.main_window,
                    "Style Applied",
                    f"Style successfully applied to {applied_count} plots."
                )
                
        except Exception as e:
            QMessageBox.warning(
                self.main_window,
                "Error",
                f"Could not apply global style. Error: {str(e)}"
            )

    def refresh_style_menu(self):
        if self.style_menu:
            self.update_plot_menu_items()

    def open_plot_objects(self,plot_info):
        try:
            object_dialog=PlotObjectListDialog(self.main_window,plot_info)
            object_dialog.exec()
        except Exception as e:
            QMessageBox.warning(
                self.main_window,
                "Error",
                f"Could not open plot objects. Error: {str(e)}"
            )

    def create_about_menu(self,menubar):
        about_menu=menubar.addMenu("About This App")
        
        # About This App action
        about_app_action=QAction("About This App",self.main_window)
        about_app_action.triggered.connect(self.show_about_dialog)
        about_menu.addAction(about_app_action)

    def show_about_dialog(self):
        from PySide6.QtWidgets import QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QVBoxLayout
        from branding import logo_pixmap

        dialog = QDialog(self.main_window)
        dialog.setWindowTitle("About DVK GUI")
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(22, 18, 22, 16)
        layout.setSpacing(16)
        header = QHBoxLayout()
        header.setSpacing(14)

        def emblem(name, size):
            label = QLabel()
            label.setAccessibleName(name + " logo")
            scale = dialog.devicePixelRatioF()
            pixmap = logo_pixmap(name).scaledToWidth(
                round(size * scale), Qt.TransformationMode.SmoothTransformation)
            pixmap.setDevicePixelRatio(scale)
            label.setPixmap(pixmap)
            return label

        header.addWidget(emblem("DVK", 68))
        header.addWidget(QLabel("<h2>DVK GUI</h2>App author · Mengqing Wang, Shaochen Hu"), 1)
        ppml = emblem("PPML", 64)
        ppml.setStyleSheet("background: transparent;")
        header.addWidget(ppml, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(header)
        guide = QLabel(
            "<h3>Quick Start Guide</h3>"
            "<p><b>Load data</b> · Choose File → Read Data for both demagnetization rounds "
            "and the optional lab field file, or open a saved project with Ctrl+O.</p>"
            "<p><b>Inspect a specimen</b> · Select a specimen and adjust the temperature range. "
            "Use the Style menu to customize the plots.</p>"
            "<p><b>Save a project</b> · Press Ctrl+S to save your inputs and settings in a .dvk file.</p>"
            "<p><b>Export results</b> · Use Export Data for results or temperature ranges. "
            "Reload ranges with File → Load Temperature. To save a plot, click its Export button.</p>"
        )
        guide.setWordWrap(True)
        guide.setMinimumWidth(360)
        layout.addWidget(guide)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(dialog.accept)
        layout.addWidget(buttons)
        dialog.resize(540, dialog.sizeHint().height())
        dialog.exec()

    def load_temperature_file(self):
        """Load temperature file and apply to specimens
        """
        if not self._has_data_loaded():
            QMessageBox.warning(
                self.main_window,
                "No Data",
                "No data is loaded. Please load data before applying temperatures."
            )
            return
        
        file_path,_=QFileDialog.getOpenFileName(
            self.main_window,
            "Load Temperature File",
            "",
            "Excel Files (*.xlsx);;CSV Files (*.csv);;Tab-Delimited Text (*.txt);;All Files (*)"
        )
        
        if not file_path:
            return
        
        try:

            loader=TemperatureLoader(self.main_window.resetclass)
            
            data=loader.load_from_file(file_path)
            
            updated_count=loader.apply_temperatures(data)
            
            if updated_count > 0:
                self._refresh_current_specimen_ui()
            summary=f"Temperature import: {updated_count} row(s) applied, {len(loader.failures)} skipped."
            self.main_window.statusBar().showMessage(summary,5000)
            if loader.failures or data.empty:
                details="\n".join(loader.failures[:10]) or "The file contains no data rows."
                if len(loader.failures)>10:
                    details+=f"\n... and {len(loader.failures)-10} more."
                QMessageBox.warning(self.main_window,"Temperature Import",summary+"\n\n"+details)
            
        except ValueError as e:
            QMessageBox.critical(
                self.main_window,
                "Invalid File Format",
                str(e)
            )
        except IOError as e:
            QMessageBox.critical(
                self.main_window,
                "File Read Error",
                f"Failed to read file: {str(e)}"
            )
        except Exception as e:
            QMessageBox.critical(
                self.main_window,
                "Error",
                f"An unexpected error occurred: {str(e)}"
            )
    
    def _refresh_current_specimen_ui(self):
        """Refresh the UI to show updated temperature ranges for current specimen
        """
        try:
            if hasattr(self.main_window,'data_tab') and self.main_window.data_tab is not None:
                data_tab=self.main_window.data_tab
                
                current_specimen=getattr(data_tab,'current_specimen',None)
                
                if current_specimen is not None:
                    if hasattr(data_tab,'populate_range_lists_from_resetdata'):
                        data_tab.populate_range_lists_from_resetdata()
                    
                    if hasattr(data_tab,'update_parameters_from_resetdata'):
                        data_tab.update_parameters_from_resetdata()
                    
                    if hasattr(data_tab,'update_plots_from_resetdata'):
                        data_tab.update_plots_from_resetdata()
                        
        except Exception as e:
            print(f"Warning: Error refreshing UI after temperature load: {e}")


    def open_read_data_dialog(self):

        from data_tab import DataReadDialog
        from project_io import confirm_replace
        if not confirm_replace(self.main_window):
            return
        
        try:
            dialog=DataReadDialog(self.main_window)
            
            dialog.data_processed.connect(self._on_data_processed)
            
            dialog.exec()
            
        except Exception as e:
            QMessageBox.warning(
                self.main_window,
                "Error",
                f"Could not open Read Data dialog. Error: {str(e)}"
            )
    
    def _on_data_processed(self,resetclass,r1_file,r2_file,labf_file):

        try:
            self.main_window.resetclass=resetclass
            self.main_window.r1_file_path=r1_file
            self.main_window.r2_file_path=r2_file
            self.main_window.labf_file_path=labf_file
            
            if hasattr(self.main_window,'data_tab') and self.main_window.data_tab is not None:
                tab = self.main_window.data_tab
                tab.set_resetdata(resetclass, r1_file, r2_file, labf_file)
                # Skip the placeholder on import. Opening a project restores its saved selection.
                if tab.specimen_combo.count() > 1:
                    tab.specimen_combo.setCurrentIndex(1)
            
            self.update_data_view_button_states(r1_file,r2_file,labf_file)
            from project_io import start_project
            self.main_window.batch_filters = {}
            start_project(self.main_window)
            
            self.refresh_style_menu()
            
            self.main_window.statusBar().showMessage("Data loaded successfully",3000)
            
        except Exception as e:
            QMessageBox.warning(
                self.main_window,
                "Error",
                f"Error updating UI after data processing: {str(e)}"
            )
    
    def open_data_view_dialog(self,data_type):
        """Open data view dialog for viewing raw data files
        """
        from data_tab import DataViewDialog
        import pandas as pd
        
        try:
            file_path=None
            title=""
            
            if data_type == 'r1':
                title="Round 1 Data"

                if hasattr(self.main_window,'r1_file_path') and self.main_window.r1_file_path:
                    file_path=self.main_window.r1_file_path
                elif hasattr(self.main_window,'data_tab') and self.main_window.data_tab:
                    file_path=getattr(self.main_window.data_tab,'r1_data',None)
                    
            elif data_type == 'r2':
                title="Round 2 Data"
                if hasattr(self.main_window,'r2_file_path') and self.main_window.r2_file_path:
                    file_path=self.main_window.r2_file_path
                elif hasattr(self.main_window,'data_tab') and self.main_window.data_tab:
                    file_path=getattr(self.main_window.data_tab,'r2_data',None)
                    
            elif data_type == 'labf':
                title="Lab Field Data"
                if hasattr(self.main_window,'labf_file_path') and self.main_window.labf_file_path:
                    file_path=self.main_window.labf_file_path
                elif hasattr(self.main_window,'data_tab') and self.main_window.data_tab:
                    file_path=getattr(self.main_window.data_tab,'labf_data',None)
            else:
                QMessageBox.warning(
                    self.main_window,
                    "Error",
                    f"Unknown data type: {data_type}"
                )
                return
            
            if file_path is None:
                QMessageBox.warning(
                    self.main_window,
                    "No Data",
                    f"{title} file has not been loaded."
                )
                return

            try:
                if file_path.endswith(('.xlsx','.xls')):
                    df=pd.read_excel(file_path)
                elif file_path.endswith('.csv'):
                    df=pd.read_csv(file_path)
                else:
                    df=pd.read_csv(file_path,sep='\t')
            except Exception as read_error:
                QMessageBox.warning(
                    self.main_window,
                    "Error",
                    f"Could not read file: {str(read_error)}"
                )
                return
            
            dialog=DataViewDialog(df,title,self.main_window)
            dialog.exec()
            
        except Exception as e:
            QMessageBox.warning(
                self.main_window,
                "Error",
                f"Could not open data view dialog. Error: {str(e)}"
            )
    
    def update_data_view_button_states(self,r1_file=None,r2_file=None,labf_file=None):
        """Update the enabled state of data view menu buttons based on loaded files

        """

        if self.data_view_r1_action is not None:
            self.data_view_r1_action.setEnabled(r1_file is not None)
        
        if self.data_view_r2_action is not None:
            self.data_view_r2_action.setEnabled(r2_file is not None)
        
        if self.data_view_labf_action is not None:
            self.data_view_labf_action.setEnabled(labf_file is not None)
    
    def get_data_view_button_states(self):

        return {
            'r1': self.data_view_r1_action.isEnabled() if self.data_view_r1_action else False,
            'r2': self.data_view_r2_action.isEnabled() if self.data_view_r2_action else False,
            'labf': self.data_view_labf_action.isEnabled() if self.data_view_labf_action else False
        }
