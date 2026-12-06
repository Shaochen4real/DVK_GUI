import sys
import os

if getattr(sys,'frozen',False) or '__compiled__' in dir():
    import tempfile
    os.environ.setdefault('MPLCONFIGDIR',tempfile.gettempdir())

import matplotlib
matplotlib.use('QtAgg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtWidgets import QSizePolicy
from PySide6.QtCore import QSize
# matplotlib.rcParams['font.size']=10
# # matplotlib.rcParams['pdf.fonttype']=42
# # matplotlib.rcParams['lines.markeredgewidth'] =1  
# # matplotlib.rcParams['lines.linewidth'] =1 
# # matplotlib.rcParams['lines.markersize']=6
# matplotlib.rcParams['font.family']='Arial'

class MplCanvas(FigureCanvas):

    
    def __init__(self,parent=None,width=5,height=4,dpi=100,fig=None):

        if fig is not None:
            self.fig=fig
            self._is_ultraplot_figure=hasattr(fig,'auto_layout')
        else:
            self.fig=Figure(figsize=(width,height),dpi=dpi,facecolor='w')
            self._is_ultraplot_figure=False
        
        self.fig.patch.set_facecolor('white')

        if hasattr(self.fig,'axes') and len(self.fig.axes) > 0:
            self.ax=self.fig.axes[0]
        else:
            self.ax=self.fig.add_subplot(111)
        
        self._logical_dpi = self.fig.dpi
        super().__init__(self.fig)
        self.setParent(parent)
        
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Expanding)
        
        self._fixed_aspect_ratio=False

        self._source_fig=None

    def setFixedAspectRatio(self,fixed=True):
        self._fixed_aspect_ratio=fixed

    def set_ultraplot_figure(self,is_ultraplot=True):
        self._is_ultraplot_figure=is_ultraplot

    def set_figure(self,fig,is_ultraplot=None):
        if is_ultraplot is None:
            is_ultraplot=hasattr(fig,'auto_layout') or hasattr(fig,'_ultraplot_figure')
        
        self._is_ultraplot_figure=is_ultraplot
        self._source_fig=fig
        
        if hasattr(fig,'axes') and len(fig.axes) > 0:
            self._source_ax=fig.axes[0]

    def _safe_tight_layout(self):
        if self._is_ultraplot_figure:
            return
        
        try:
            if hasattr(self.fig,'_ultraplot_figure') or hasattr(self.fig,'auto_layout'):
                self._is_ultraplot_figure=True
                return
            self.fig.tight_layout(pad=0.5)
        except Exception:
            pass

    def clear_plot(self):
        self.ax.clear()
        self.draw()

    def update_plot(self):
        self._safe_tight_layout()
        self.draw()

    def save_plot(self,filename,**kwargs):
        default_kwargs={
            'dpi': 300,
            'bbox_inches': 'tight',
            'facecolor': 'white',
            'edgecolor': 'none'
        }
        default_kwargs.update(kwargs)
        self.fig.savefig(filename,**default_kwargs)

    def set_background_color(self,color='white'):
        self.fig.patch.set_facecolor(color)
        self.ax.set_facecolor(color)
        self.draw()

    def get_figure(self):
        return self.fig

    def get_axes(self):
        return self.ax
    
    def figure_geometry(self):
        """Return logical inches and physical DPI for the current Qt screen."""
        dpi = self._logical_dpi
        return (max(1, self.width()) / dpi, max(1, self.height()) / dpi,
                dpi * self.device_pixel_ratio)

    def resize_figure_to_widget(self):
        if self.width() <= 0 or self.height() <= 0:
            return False

        width, height, dpi = self.figure_geometry()
        # QtAgg normally records this when constructing the canvas. A replacement
        # figure also needs the unscaled baseline for later screen changes.
        self.fig._original_dpi = self._logical_dpi
        self.fig.set_dpi(dpi)
        self.fig.set_size_inches(width, height, forward=False)
        self._safe_tight_layout()
        return True

    def _resize_figure_to_canvas(self):
        return self.resize_figure_to_widget()
    
    def _rerender_source_figure(self):
        pass
