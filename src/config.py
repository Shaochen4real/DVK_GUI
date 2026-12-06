
class LayoutConfig:
    """Layout configuration class - Centralized management of all UI layout parameters"""
    
    MAIN_WINDOW={
        'title':'DVK GUI',
        'size':(1200,800),
        'margins':(5,5,5,5),
        'spacing':0
    }
    RANGE_VALUES={
        'min':1,
        'max':100,
        'default_up':100,
        'default_down':1
    }
    
    DATA_TAB={
        'top_layout_spacing':15,
        
        'specimen_group':{
            'title':'Current Specimen',
            'label_text':'Specimen:',
            'max_width':300,
            'min_width':280,
            'margins':(8,8,8,8),
            'spacing':6,
            'label_width':70,
            'combo_min_width':130,
            'combo_max_height':26,
            'button_width':65,
            'button_max_height':26
        },
        
        'range_group':{
            'title':'Temperature Range',
            'up_label':'Upper:',   
            'down_label':'Lower:', 
            'max_width':240,
            'min_width':220,
            'margins':(8,8,8,8),
            'spacing':6,
            'label_width':65,
            'combo_min_width':100,
            'combo_max_height':26
        },
        
        'filter_group':{
            'title':'RESET results, DANG and MAD',
            'margins':(10,10,10,10),
            'spacing':8,
            'input_width':80, 
            'label_min_width':90,
            'center_align':True 
        },
        
        'plots_container':{
            'title':'Specimen Plots',
            'margins':(10,10,10,10),
            'spacing':5,
            'scroll_margins':(5,5,5,5),
            'grid_spacing':10,
            'plot_min_size':(350,350),
            'plot_margins':(10,10,10,10),
            'plot_spacing':5,
            'control_spacing':5,
            'button_max_width':80,
            'canvas_min_size':(300,300)
        },
        
        'data_group':{
            'title':'SPD parameters',
            'min_width':160,
            'max_width':180,
            'margins':(6,6,6,6),
            'spacing':4,
            'container_spacing':1,
            'display_min_height':24,
            'display_max_height':28
        }
    }
    

    FIXED_PLOT_CONFIG={
        'width_ratio':0.40,            
        'aspect_ratio':1.05,           
        'grid_columns':2,               
        'grid_rows':3,                 
        'grid_spacing':10,              
        'container_margins':(5,5,5,5),
        'width_ratio_min':0.20,       
        'width_ratio_max':0.80,        
        'width_ratio_step':0.02          
    }
    
    SELECTION_TAB={
        'main_margins':(10,10,10,10),
        'main_spacing':10,
        'content_spacing':15,
        'tree_plot_ratio':(1,6),
        
        'tree_group':{
            'title':'Sample Tree',
            'margins':(10,10,10,10),
            'spacing':8,
            'info_margins':5,
            'button_spacing':5,
            'button_max_width':100
        },
        
        'plot_group':{
            'title':'Selection Preview',
            'margins':(10,10,10,10),
            'spacing':8,
            'button_spacing':5
        },
        
        'preview_group':{
            'title':'Selection Preview',
            'min_width':400,
            'max_width':500,
            'margins':(10,10,10,10),
            'spacing':5,
            'canvas_size':(4,3,80)  
        }
    }
    
    MENU_STYLES={
        'menu_bar':{
            'background_color':'#f0f0f0',
            'border_bottom':'1px solid #ccc'
        },
        'menu_bar_item':{
            'background_color':'transparent',
            'padding':'5px 10px',
            'margin':'2px',
            'border':'2px solid #cccccc', 
            'border_radius':'3px'
        },
        'menu_bar_item_selected':{
            'background_color':'#e0e0e0',
            'border':'2px solid #999999'  
        },
        'menu_bar_item_pressed':{
            'background_color':'#d0d0d0'
        },
        'menu':{
            'border':'1px solid #999',
            'background_color':'white'
        },
        'menu_item':{
            'padding':'5px 20px',
            'border':'none'
        },
        'menu_item_selected':{
            'background_color':'#e0e0e0'
        }
    }
    
    COLOR_PICKER_STYLES={
        'color_preview':{
            'border':'1px solid #000',
            'border_radius':'3px'
        },
        'marker_preview':{
            'border':'1px solid black'
        }
    }
    
    STYLES={
        'label':{
            'font_weight':'bold',
            'color':'#333333',
            'font_size':{
                'small':'11pt',
                'normal':'12pt',
                'medium':'12pt',
                'large':'14pt'
            }
        },
        'tree':{
            'background_color':'#ffffff',
            'border':'1px solid #cccccc',
            'selection_color':'#0078d4',
            'font_size':'11pt',
            'item_padding':'2px 4px'
        },
        'combobox':{
            'background_color':'#ffffff',
            'border':'1px solid #cccccc',
            'border_radius':'3px',
            'padding':'4px',
            'font_size':'11pt',
            'font_family':'Arial,sans-serif',
            'focus_border':'2px solid #0078d4',
            'hover_bg':'#f0f0f0'
        },
        'button':{
            'background_color':'#f0f0f0',
            'border':'1px solid #cccccc',
            'border_radius':'3px',
            'padding':'4px 8px',
            'font_size':'11pt',
            'font_weight':'normal',
            'color':'#333333',
            'hover_bg':'#e0e0e0',
            'pressed_bg':'#d0d0d0',
            'disabled_bg':'#f8f8f8',
            'disabled_color':'#999999',
            'min_height':'25px',
            'min_width':'80px'
        },
        'data_display':{
            'background_color':'#ffffff',
            'border':'1px solid #cccccc',
            'border_radius':'3px',
            'padding':'4px',
            'font_family':'Arial,sans-serif',
            'font_size':'11pt',
            'font_weight':'normal',
            'color':'#333333',
            'readonly_bg':'#f8f9fa'
        },
        'lineedit':{
            'background_color':'#ffffff',
            'border':'1px solid #cccccc',
            'border_radius':'3px',
            'padding':'4px',
            'font_size':'11pt',
            'font_family':'Arial,sans-serif',
            'focus_border':'2px solid #0078d4'
        },
        'filter_colors':{
            'match_background':'#d4edda',    
            'match_border':'2px solid #28a745',
            'match_text':'#0066cc',          
            'no_match_background':'#f8d7da', 
            'no_match_border':'2px solid #dc3545',
            'no_match_text':'#cc0000',      
            'default_background':'#ffffff', 
            'default_text':'#333333'         
        },
        'data_label':{
            'background_color':'#f0f0f0',
            'border':'1px solid #ccc',
            'border_radius':'3px',
            'padding':'2px',
            'fixed_height':'20px'
        }
    }
    
    COLORS={
        'plot_colors':[
            '#1f77b4','#ff7f0e','#2ca02c','#d62728','#9467bd',
            '#8c564b','#e377c2','#7f7f7f','#bcbd22','#17becf'
        ]
    }
    
    PLOT_TITLES=[
        "Rresetplot",     
        "R1R2MTchange",  
        "R1zplot",        
        "R2zplot",       
        "R1eqplot",      
        "R2eqplot"        
    ]
    
    TOP_PARAMETER_LABELS=[
        r"$B_{reset}(μT):$",
        r"$NRM MAD:$",
        r"$NRM DANG:$",
        r"$B_{lab}(μT):$",
        r"$CoRM MAD:$",
        r"$CoRM DANG:$"
    ]
    
    TOP_PARAMETER_ATTRS=[
        "B_reset_formatted",
        "R1mad_free",
        "R1dang",
        "RESETlabB",
        "R2mad_free",
        "R2dang"
    ]
    
    SIDE_PARAMETER_LABELS=[
        r"$n$",
        r"$f$",
        r"$f_{vds}$",
        r"$FRAC$",
        r"$g$",
        r"$GAP_{max}$",
        r"$q$",
        r"$k'$",
        r"$SCAT$",
        r"$\beta$",
        r"$Slop$",
        r"$HTslop$",
        r"$Slop/HTslop$"
    ]
    
    SIDE_PARAMETER_ATTRS=[
        "n",
        "f",
        "fvds",
        "frac",
        "g",
        "gap_max",
        "q",
        "k_prime",
        "scat",
        "beta",
        "kbanc",
        "addk",
        "k_addk_ratio"
    ]
    
    PLOT_STYLE_CONFIG={
        "Rresetplot":{
            "IZZImarker":"o",
            "ZIcolor":"#00FF00",
            "linestyle":"-",
            "marksize":8,
            "pcalinestyle":"--",
            "pcalinewidth":3,
            "pcaalpha":0.5,
            "pcacolor":"#000000",
            "araiunit":"Am^2"
        },
        "R1R2MTchange":{
            "R1color":"#0000FF",
            "R2color":"#FF0000",
            "R1marker":"o",
            "R1linestyle":"-",
            "R1linewidth":1,
            "R1marksize":6,
            "R2marker":"o",
            "R2linestyle":"-",
            "R2linewidth":1,
            "R2marksize":6
        },
        "R1zplot":{
            "markersize":8,
            "linewidth":0.7,
            "linestyle":"-"
        },
        "R2zplot":{
            "markersize":8,
            "linewidth":0.7,
            "linestyle":"-"
        },
        "R1eqplot":{
            "markersize":4,
            "linewidth":1
        },
        "R2eqplot":{
            "markersize":4,
            "linewidth":1
        }
    }
    
    GROUPBOX_STYLES={
        'default':{
            'border':'1px solid #dddddd',
            'border_radius':'3px',
            'margin_top':'8px',
            'padding_top':'8px',
            'background_color':'#f5f5f5', 
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'16pt'       
        },
        

        'specimen_group':{
            'border':'1px solid #dddddd',
            'border_radius':'3px',
            'margin_top':'8px',
            'padding_top':'8px',
            'background_color':'#f5f5f5', 
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'13pt'       
        },
        
        'range_group':{
            'border':'1px solid #dddddd',
            'border_radius':'3px',
            'margin_top':'8px',
            'padding_top':'8px',
            'background_color':'#f5f5f5', 
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'13pt'       
        },
        
        'control_group':{
            'border':'1px solid #dddddd',
            'border_radius':'3px',
            'margin_top':'8px',
            'padding_top':'8px',
            'background_color':'#f5f5f5', 
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'13pt'      
        },
        
        'data_display_group':{
            'border':'1px solid #dddddd',
            'border_radius':'3px',
            'margin_top':'8px',
            'padding_top':'8px',
            'background_color':'#f5f5f5', 
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'13pt'    
        },
        
        'plots_container':{
            'border':'1px solid #dddddd',
            'border_radius':'3px',
            'margin_top':'8px',
            'padding_top':'8px',
            'background_color':'#f5f5f5', 
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'13pt'    
        },
        
        'data_group':{
            'border':'1px solid #dddddd',
            'border_radius':'3px',
            'margin_top':'8px',
            'padding_top':'8px',
            'background_color':'#f5f5f5', 
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'13pt'    
        },
        
        'filter_group':{
            'border':'1px solid #dddddd',
            'border_radius':'3px',
            'margin_top':'8px',
            'padding_top':'8px',
            'background_color':'#f5f5f5',
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'13pt'    
        },
        
       
        'tree_group':{
            'border':'1px solid #dddddd',
            'border_radius':'3px',
            'margin_top':'8px',
            'padding_top':'8px',
            'background_color':'#f5f5f5', 
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'13pt'       
        },
        
        'individual_plot':{
            'border':'1px solid #cccccc',
            'border_radius':'3px',
            'margin_top':'5px',
            'padding_top':'5px',
            'background_color':'#f8f8f8', 
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'13pt'       
        }
    }
    
    DATA_READ_DIALOG={
        'window_title':'Read Data',
        'min_width':500,
        'spacing':15,
        'margins':(20,20,20,20),
        'title_text':'Select Data Files',
        'title_style':'font-size:16px; font-weight:bold; margin-bottom:10px;',
        'button_min_width':150,
        'process_btn_min_width':120,
        'cancel_btn_min_width':80,
        'path_label_default':'No file selected',
        'path_label_unselected_style':'color:#666; font-style:italic;',
        'path_label_selected_style':'color:#333;',
        'process_btn_style':'''
            QPushButton {
                background-color:#4CAF50;
                color:white;
                font-weight:bold;
                padding:8px 16px;
                border-radius:4px;
            }
            QPushButton:hover {
                background-color:#45a049;
            }
            QPushButton:disabled {
                background-color:#cccccc;
                color:#666666;
            }
        ''',
        'buttons':{
            'r1_text':'Select Round 1 file',
            'r2_text':'Select Round 2 file',
            'labf_text':'Select Lab field',
            'process_text':'Process Data',
            'cancel_text':'Cancel'
        },
        'file_dialog':{
            'r1_title':'Select Round 1 File',
            'r2_title':'Select Round 2 File',
            'labf_title':'Select Lab Field File',
            'filter':'Data Files (*.xlsx *.xls *.csv *.txt);;Excel Files (*.xlsx *.xls);;CSV Files (*.csv);;Text Files (*.txt);;All Files (*)'
        }
    }
    
    PROGRESS_DIALOG={
        'window_title':'Processing',
        'initial_text':'Processing data...',
        'cancel_text':'Cancel',
        'min_value':0,
        'max_value':100,
        'style':'''
            QProgressDialog {
                min-width:350px;
            }
            QProgressBar {
                border:1px solid #ccc;
                border-radius:5px;
                text-align:center;
                height:20px;
            }
            QProgressBar::chunk {
                background-color:#4CAF50;
                border-radius:4px;
            }
        ''',
        'messages':{
            'reading':'Reading data files...',
            'validating':'Validating data...',
            'loaded':'Data loaded,preparing for processing...',
            'r1_processing':'Processing Round 1 data...',
            'r2_processing':'Processing Round 2 data...',
            'creating_reset':'Creating RESET data structure...',
            'complete':'Complete!'
        }
    }
    

    DATA_VIEW_DIALOG={
        'min_size':(800,600),
        'default_size':(900,700),
        'spacing':10,
        'margins':(15,15,15,15),
        'title_style':'font-size:16px; font-weight:bold; margin-bottom:5px;',
        'info_label_style':'color:#666; font-size:12px;',
        'close_btn_min_width':80,
        'close_btn_style':'''
            QPushButton {
                background-color:#f0f0f0;
                border:1px solid #ccc;
                border-radius:4px;
                padding:6px 16px;
            }
            QPushButton:hover {
                background-color:#e0e0e0;
            }
        ''',
        'table_style':'''
            QTableWidget {
                background-color:white;
                gridline-color:#d0d0d0;
                font-size:13px;
            }
            QTableWidget::item {
                padding:4px;
            }
            QTableWidget::item:selected {
                background-color:#0078d4;
                color:white;
            }
            QHeaderView::section {
                background-color:#f0f0f0;
                padding:6px;
                border:1px solid #d0d0d0;
                font-weight:bold;
            }
        ''',
        'buttons':{
            'close_text':'Close'
        },
        'messages':{
            'no_data':'No data to display',
            'no_data_available':'No data available'
        }
    }

    DATA_MAPPING_DIALOG={
        'min_size':(900,600),
        'default_size':(1000,700),
        'spacing':15,
        'margins':(25,25,25,25),
        'header_font':('Arial',16),
        'header_style':'color:#1f2937; margin-bottom:10px;',
        'desc_style':'color:#6b7280; font-size:14px; margin-bottom:20px;',
        'label_style':'font-weight:600; color:#4b5563; min-width:120px;',
        'preview_label_style':'font-weight:600; color:#4b5563; margin-bottom:10px;',
        'preview_table_max_height':300,
        'groupbox_style':'''
            QGroupBox {
                font-size:14px;
                font-weight:bold;
                color:#374151;
                border:2px solid #e5e7eb;
                border-radius:8px;
                margin-top:10px;
                padding-top:10px;
                background-color:#f9fafb;
            }
            QGroupBox::title {
                subcontrol-origin:margin;
                left:10px;
                padding:0 5px 0 5px;
                background-color:#f9fafb;
            }
        ''',
        'combo_style':'''
            QComboBox {
                padding:8px 12px;
                border:2px solid #d1d5db;
                border-radius:6px;
                background-color:white;
                font-size:15px;
                min-width:200px;
            }
            QComboBox:hover {
                border-color:#9ca3af;
            }
            QComboBox:focus {
                border-color:#3b82f6;
                outline:none;
            }
        ''',
        'table_style':'''
            QTableWidget {
                background-color:white;
                border:1px solid #e5e7eb;
                border-radius:6px;
                gridline-color:#f3f4f6;
                font-size:14px;
            }
            QTableWidget::item {
                padding:8px;
                border-bottom:1px solid #f3f4f6;
            }
            QTableWidget::item:selected {
                background-color:#eff6ff;
                color:#1d4ed8;
            }
            QTableWidget::item:hover {
                background-color:#f8fafc;
            }
            QHeaderView::section {
                background-color:#f3f4f6;
                padding:8px 12px;
                border:none;
                border-right:1px solid #e5e7eb;
                border-bottom:2px solid #d1d5db;
                font-weight:600;
                color:#374151;
                font-size:14px;
            }
            QHeaderView::section:first {
                border-top-left-radius:6px;
            }
            QHeaderView::section:last {
                border-top-right-radius:6px;
                border-right:none;
            }
        ''',
        'cancel_btn_style':'''
            QPushButton {
                background-color:#6b7280;
                color:white;
                border:none;
                padding:10px 20px;
                border-radius:6px;
                font-weight:600;
                font-size:15px;
                min-width:100px;
            }
            QPushButton:hover {
                background-color:#4b5563;
            }
            QPushButton:pressed {
                background-color:#374151;
            }
        ''',
        'apply_btn_style':'''
            QPushButton {
                background-color:#3b82f6;
                color:white;
                border:none;
                padding:10px 20px;
                border-radius:6px;
                font-weight:600;
                font-size:13px;
                min-width:120px;
            }
            QPushButton:hover {
                background-color:#2563eb;
            }
            QPushButton:pressed {
                background-color:#1d4ed8;
            }
        ''',
        'texts':{
            'header':'Map Imported Data to Test Structure',
            'description':'Select which columns from your imported data correspond to the test data structure:',
            'required_group':'Required Field Mappings',
            'optional_group':'Optional Data Columns',
            'site_label':'Site Column:',
            'sample_label':'Sample Column:',
            'preview_label':'Data Preview (first 10 rows):',
            'cancel_btn':'Cancel',
            'apply_btn':'Apply Mapping'
        }
    }

    UI_TEXTS={
        'select_specimen':'Select a specimen...',
        'select_site':'Select a site...',
        'no_data':'(No Data)',
        'default_value':'--',
        'export':'Export',
        'restore_default':'Restore Default',
        'ok':'OK',
        'cancel':'Cancel',
        'close':'Close'
    }

    EDIT_LABELS_DIALOG={
        'window_title':'Edit Plot Labels',
        'min_width':400,
        'labels':{
            'x_label':'X Label:',
            'y_label':'Y Label:',
            'title':'Title:'
        }
    }
    

    LATEX_CONFIG={
        'subscript_style':'font-size:75%',
        'superscript_style':'font-size:75%',
        'greek_map':{
            r'\sigma':'σ',r'\beta':'β',r'\alpha':'α',
            r'\gamma':'γ',r'\delta':'δ',r'\epsilon':'ε',
            r'\theta':'θ',r'\lambda':'λ',r'\mu':'μ',
            r'\pi':'π',r'\rho':'ρ',r'\phi':'φ',
            r'\omega':'ω',r'\Sigma':'Σ',r'\Delta':'Δ',
        }
    }

    FILTER_VALIDATION={
        'pattern':r'\s*(?:>=|<=|!=|>|<|=)?\s*-?\d+(?:\.\d+)?\s*',
        'validator_pattern':r'\s*$|^\s*(?:>=|<=|!=|>|<|=)?\s*-?\d+(?:\.\d+)?\s*',
        'error_tip':'Use >,>=,<,<=,!= or=followed by a number (e.g. ">=3.5").',
        'invalid_style':'''
            QLineEdit[invalid="true"] {
                border:1px solid #dc3545;
                background-color:#fff5f5;
            }
        '''
    }
    

    CANVAS_DEFAULTS={
        'dpi':100,
        'width_inch':5.0,
        'height_inch':4.0,
        'fallback_screen_width':1200
    }

    PREVIEW_STYLES={

        'preview_group':{
            'title':'Selection Preview',
            'min_width':600,
            'max_width':2000,
            'margins':(5,5,5,5),
            'spacing':5,
            'border':'1px solid #dddddd',
            'border_radius':'3px',
            'margin_top':'8px',
            'padding_top':'8px',
            'background_color':'#f5f5f5',
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'14pt'       
        },

        'single_site_group':{
            'title':'Single Site Preview',
            'border':'1px solid #dddddd',
            'border_radius':'3px',
            'margin_top':'8px',
            'padding_top':'8px',
            'background_color':'#f5f5f5', 
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'14pt',     
            'margins':(5,5,5,5),
            'spacing':5
        },

        'all_site_group':{
            'title':'All Site Preview',
            'border':'1px solid #dddddd',
            'border_radius':'3px',
            'margin_top':'8px',
            'padding_top':'8px',
            'background_color':'#f5f5f5', 
            'title_color':'#333333',
            'title_font_weight':'bold',
            'title_font_size':'14pt',     
            'margins':(5,5,5,5),
            'spacing':5
        },

        'site_selector':{
            'label_text':'Site:',
            'label_font_size':'11pt',
            'label_color':'#333333',
            'label_font_weight':'normal',
            'combo_min_width':130,
            'combo_background':'#ffffff',
            'combo_border':'1px solid #cccccc',
            'combo_border_radius':'3px',
            'combo_padding':'4px',
            'combo_font_size':'11pt',
            'combo_max_height':'26px',
            'combo_hover_bg':'#f0f0f0',
            'combo_focus_border':'2px solid #0078d4'
        },

        'canvas':{
            'width':4,
            'height':3,
            'dpi':80,
            'background_color':'#ffffff', 
            'border':'1px solid #dddddd',
            'border_radius':'2px'
        },

        'export_button':{
            'text':'Export Plots',
            'font_size':'11pt',
            'padding':'4px 8px',
            'background_color':'#f0f0f0',
            'color':'#333333',
            'border':'1px solid #cccccc',
            'border_radius':'3px',
            'font_weight':'normal',
            'min_height':'25px',
            'min_width':'80px',
            'hover_bg':'#e0e0e0',
            'pressed_bg':'#d0d0d0',
            'disabled_bg':'#f8f8f8',
            'disabled_color':'#999999'
        }
    }

    ADAPTIVE_FONT={
        'min_font_size':8,    
        'max_font_size':14,   
        'default_font_size':11, 
        'scaling_factor':0.8,  
        'enable_auto_scale':True  
    }

    SELECTION_TAB_STYLES={
        'selection_info':{
            'font_size':'11pt',
            'color':'#333333',
            'padding':'5px',
            'background_color':'#f0f0f0',
            'border':'1px solid #ccc',
            'border_radius':'3px',
            'fixed_height':'30px'
        },
        
        'splitter':{
            'handle_width':'0.5px',
            'handle_height':'100%',
            'handle_margin':'0px',
            'handle_padding':'0px',
            'handle_background':'#e8e8e8',
            'handle_hover_background':'#d0d0d0',
            'handle_pressed_background':'#c4c4c4',
            'handle_border_radius':'3px'
        }
    }

    @classmethod
    def get_groupbox_style(cls,style_name='default'):
        """Get QGroupBox style with enhanced title font (size +5,bold)
        """
        style=cls.GROUPBOX_STYLES.get(style_name,cls.GROUPBOX_STYLES['default'])
        title_font_size=style.get('title_font_size','16pt')
        title_font_weight=style.get('title_font_weight','bold')
        
        return f"""
            QGroupBox {{
                border:{style['border']};
                border-radius:{style['border_radius']};
                margin-top:{style['margin_top']};
                padding-top:{style['padding_top']};
                background-color:{style['background_color']};
                font-size:{title_font_size};
                font-weight:{title_font_weight};
            }}
            QGroupBox::title {{
                subcontrol-origin:margin;
                left:10px;
                padding:0 5px 0 5px;
                color:{style['title_color']};
            }}
        """
    
    @classmethod
    def get_menu_bar_style(cls):
        """Get menu bar style"""
        menu_style=cls.MENU_STYLES
        return f"""
            QMenuBar {{
                background-color:{menu_style['menu_bar']['background_color']};
                border-bottom:{menu_style['menu_bar']['border_bottom']};
            }}
            QMenuBar::item {{
                background-color:{menu_style['menu_bar_item']['background_color']};
                padding:{menu_style['menu_bar_item']['padding']};
                margin:{menu_style['menu_bar_item']['margin']};
                border:{menu_style['menu_bar_item']['border']};
                border-radius:{menu_style['menu_bar_item']['border_radius']};
            }}
            QMenuBar::item:selected {{
                background-color:{menu_style['menu_bar_item_selected']['background_color']};
                border:{menu_style['menu_bar_item_selected']['border']};
            }}
            QMenuBar::item:pressed {{
                background-color:{menu_style['menu_bar_item_pressed']['background_color']};
            }}
            QMenu {{
                border:{menu_style['menu']['border']};
                background-color:{menu_style['menu']['background_color']};
            }}
            QMenu::item {{
                padding:{menu_style['menu_item']['padding']};
                border:{menu_style['menu_item']['border']};
            }}
            QMenu::item:selected {{
                background-color:{menu_style['menu_item_selected']['background_color']};
            }}
        """
    
    @classmethod
    def get_adaptive_font_size(cls,text,available_width,base_font_size=9):
        """Calculate adaptive font size based on available width"""
        if not cls.ADAPTIVE_FONT['enable_auto_scale']:
            return base_font_size
            
        char_width_ratio=0.6  
        estimated_width=len(text) * base_font_size * char_width_ratio
        
        if estimated_width <= available_width:
            return min(base_font_size,cls.ADAPTIVE_FONT['max_font_size'])
        
        scale_factor=available_width / estimated_width
        new_font_size=int(base_font_size * scale_factor * cls.ADAPTIVE_FONT['scaling_factor'])
        
        return max(cls.ADAPTIVE_FONT['min_font_size'],min(new_font_size,cls.ADAPTIVE_FONT['max_font_size']))
    
    @classmethod
    def get_selection_info_style(cls):
        """Get selection info label style"""
        info_style=cls.SELECTION_TAB_STYLES['selection_info']
        
        return f"""
            QLabel {{
                font-size:{info_style['font_size']};
                color:{info_style['color']};
                padding:{info_style['padding']};
                background-color:{info_style['background_color']};
                border:{info_style['border']};
                border-radius:{info_style['border_radius']};
            }}
        """
    
    @classmethod
    def get_selection_splitter_style(cls):
        """Get selection splitter style"""
        splitter_style=cls.SELECTION_TAB_STYLES['splitter']
        
        return f"""
            QSplitter::handle {{
                width:{splitter_style['handle_width']};
                height:{splitter_style['handle_height']};
                margin:{splitter_style['handle_margin']};
                padding:{splitter_style['handle_padding']};
                background:{splitter_style['handle_background']};
                border-radius:{splitter_style['handle_border_radius']};
            }}
            QSplitter::handle:horizontal {{
                width:{splitter_style['handle_width']};
            }}
            QSplitter::handle:vertical {{
                height:{splitter_style['handle_height']};
            }}
            QSplitter::handle:hover {{
                background:{splitter_style['handle_hover_background']};
            }}
            QSplitter::handle:pressed {{
                background:{splitter_style['handle_pressed_background']};
            }}
        """
    
    @classmethod
    def get_preview_group_style(cls):
        """Get main preview group style"""
        style=cls.PREVIEW_STYLES['preview_group']
        title_font_size=style.get('title_font_size','14pt')
        return f"""
            QGroupBox {{
                border:{style['border']};
                border-radius:{style['border_radius']};
                margin-top:{style['margin_top']};
                padding-top:{style['padding_top']};
                background-color:{style['background_color']};
                font-size:{title_font_size};
                font-weight:{style['title_font_weight']};
            }}
            QGroupBox::title {{
                subcontrol-origin:margin;
                left:10px;
                padding:0 5px 0 5px;
                color:{style['title_color']};
            }}
        """
    
    @classmethod
    def get_preview_subgroup_style(cls,group_type='single_site'):
        """Get preview subgroup style"""
        if group_type == 'single_site':
            style=cls.PREVIEW_STYLES['single_site_group']
        else:
            style=cls.PREVIEW_STYLES['all_site_group']
        
        title_font_size=style.get('title_font_size','14pt')
        return f"""
            QGroupBox {{
                border:{style['border']};
                border-radius:{style['border_radius']};
                margin-top:{style['margin_top']};
                padding-top:{style['padding_top']};
                background-color:{style['background_color']};
                font-size:{title_font_size};
                font-weight:{style['title_font_weight']};
            }}
            QGroupBox::title {{
                subcontrol-origin:margin;
                left:8px;
                padding:0 4px 0 4px;
                color:{style['title_color']};
            }}
        """

