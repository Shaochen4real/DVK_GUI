"""Plotting extensions and backwards-compatible entry points for RESET analysis.

All fits and temperature changes are implemented in reset_model. The subclasses
here add plot coordinates, drawing methods and lazy standalone figure caches.
"""

import numpy as np
import ultraplot as upt
from matplotlib import font_manager, ticker
from matplotlib.pyplot import MultipleLocator
import matplotlib.pyplot as plt

if __package__:
    from . import reset_model as model
    from .numpy_utils import PCA
    from .plot_labels import adjust_text
else:
    import reset_model as model
    from numpy_utils import PCA
    from plot_labels import adjust_text

calculate_int = model.calculate_int
fisher_mean = model.fisher_mean
drc = model.drc

upt.rc.cycle='tab10'
upt.rc['figure.facecolor']='white'
# Use the same installed face for regular text, math labels and exponents.
_available_fonts = {font.name for font in font_manager.fontManager.ttflist}
_plot_font = next(name for name in ('Arial', 'Liberation Sans', 'DejaVu Sans')
                  if name in _available_fonts)
plt.rcParams.update({
    'font.family': _plot_font,
    'font.style': 'normal',
    'mathtext.fontset': 'custom',
    'mathtext.rm': _plot_font,
    'mathtext.sf': _plot_font,
    'mathtext.it': _plot_font + ':italic',
    'mathtext.bf': _plot_font + ':bold',
    'mathtext.cal': _plot_font,
    'mathtext.default': 'regular',
    'pdf.fonttype': 42,
})
MAGNETIZATION_UNIT='Am^2'

DEFAULT_FIGSIZE=None

def get_default_figsize():
    return DEFAULT_FIGSIZE if DEFAULT_FIGSIZE else (6,6)


def precision_formatter(ax,axis='x',exp=0):
    if axis == 'x':
        ticks=ax.get_xticks()
    else:
        ticks=ax.get_yticks()

    scaled_ticks=[t/(10**exp) for t in ticks if abs(t) > 1e-15]

    if len(scaled_ticks) > 1:
        intervals=[abs(scaled_ticks[i] - scaled_ticks[i-1])
                    for i in range(1,len(scaled_ticks))]
        min_interval=min(intervals)
        decimal_places=max(2,min(4,int(-np.log10(min_interval)) + 1))
    else:
        decimal_places=2

    def formatter(x,pos):
        if abs(x) < 1e-15:
            return '0'

        scaled_value=x/(10**exp)

        if abs(scaled_value - round(scaled_value)) < 1e-10:
            return f'{int(round(scaled_value))}'

        formatted=f'{scaled_value:.{decimal_places}f}'

        parts=formatted.split('.')
        if len(parts) > 1:
            decimal_part=parts[1].rstrip('0')
            if decimal_part:
                return f'{parts[0]}.{decimal_part}'
            else:
                return parts[0]
        return formatted

    return ticker.FuncFormatter(formatter)

def equallime(allo):
    all=np.vstack((allo,[0,0,0]))
    x=np.ravel(allo[:,0])
    y=np.ravel(allo[:,1:3])
    x0=np.ravel(all[:,0])
    y0=np.ravel(all[:,1:3])
    M_array=np.array([np.min(x),np.min(y),np.max(x),np.max(y)])
    M_array0=np.array([np.min(x0),np.min(y0),np.max(x0),np.max(y0)])
    abs_max=np.abs(M_array[np.argmax(np.abs(M_array))])
    X_absmax=x[np.argmax(np.abs(x))]
    Y_absmax=y[np.argmax(np.abs(y))]
    if X_absmax>=0 and Y_absmax>=0:
        OUTer=np.abs((abs_max-np.min(M_array0[0:2]))/10)
        ylm=[np.min(M_array0[0:2])-OUTer,abs_max+OUTer]
        xlm=[np.min(M_array0[0:2])-OUTer,abs_max+OUTer]
    elif X_absmax<=0 and Y_absmax>=0:
        OUTer=np.abs((abs_max+np.max(np.abs(M_array0[1:3])))/10)
        ylm=[-np.max(np.abs(M_array0[1:3]))-OUTer,abs_max+OUTer]
        xlm=[-abs_max-OUTer,np.max(np.abs(M_array0[1:3]))+OUTer]
    elif X_absmax<=0 and Y_absmax<=0:
        OUTer=np.abs((np.max(M_array0[2:4])+abs_max)/10)
        ylm=[-abs_max-OUTer,np.max(M_array0[2:4])+OUTer]
        xlm=[-abs_max-OUTer,np.max(M_array0[2:4])+OUTer]
    elif X_absmax>=0 and Y_absmax<=0:
        OUTer=np.abs((max(np.abs(M_array0[0]),np.abs(M_array0[3]))+abs_max)/10)
        ylm=[-abs_max-OUTer,max(np.abs(M_array0[0]),np.abs(M_array0[3]))+OUTer]
        xlm=[-max(np.abs(M_array0[0]),np.abs(M_array0[3]))-OUTer,abs_max+OUTer]
    return ylm ,xlm

def Eztypeax(ax,allo,xlabel='E',ylabel=r'$N \bullet UP \square$' ):
    """
    Equal X-axis range for z plot
    """

    ylm,xlm=equallime(allo)

    X_ticks =ax.get_xticks()[1]-ax.get_xticks()[0]
    Xformatted_value="{:.0e}".format(X_ticks)
    Xmantissa,Xexponente=Xformatted_value.split('e')
    Xexponent =int(Xexponente)
    Xlatex_string=r'{}×$10^{{{}}}$'.format(Xmantissa,Xexponent)
    xlimp= xlm[1]
    ylimp= ylm[1]
    ax.text(0,ylimp,ylabel,ha='center',va='bottom',transform=ax.transData)
    ax.text(xlimp+X_ticks*0.15,-X_ticks*0.15,xlabel,transform=ax.transData)
    ax.format(grid=False,xlim=xlm,ylim=ylm,xloc='zero',yloc='zero',xticklabels=False,yticklabels=False,)

    return Xlatex_string
def EqualArea(Pl):

    Pl_array=np.atleast_1d(Pl)
    Pl_adjusted=np.abs(Pl_array)
    result=90 - np.sqrt(2.)*90.*np.sin(np.radians(90. - Pl_adjusted)/2.)

    if np.isscalar(Pl):
        return float(result[0])
    else:
        return result


def alphacirc(c_dec,c_inc,alpha):

    alpha=np.radians(alpha)
    t=np.zeros((3,3))
    t[2]=drc.dir2cart([c_dec,c_inc])
    plane1=[c_dec,c_inc - 90.]
    plane2=[c_dec + 90.,0]

    t[0]=drc.dir2cart(plane1)
    t[1]=drc.dir2cart(plane2)
    t=t.transpose()
    npts=201
    xnum=float(npts - 1.)/2.
    v=[0,0,0]
    PTS=[]
    for i in range(npts):
        psi=float(i)*np.pi/xnum
        v[0]=np.sin(alpha)*np.cos(psi)
        v[1]=np.sin(alpha)*np.sin(psi)
        if alpha == np.pi/2.:
            v[2]=0.
        else:
            v[2]=np.sqrt(1. - v[0]**2 - v[1]**2)
        elli=[0,0,0]
        for j in range(3):
            for k in range(3):
                elli[j]=elli[j] + t[j][k]*v[k]
        PTS.append(drc.cart2dir(elli))
    pts_array=np.array(PTS)
    upper_mask=pts_array[:,1] > 0
    lower_mask=~upper_mask

    xpos=np.radians(pts_array[upper_mask,0]).tolist()
    ypos=EqualArea(-pts_array[upper_mask,1]).tolist()

    xneg=np.radians(pts_array[lower_mask,0]).tolist()
    yneg=EqualArea(pts_array[lower_mask,1]).tolist()

    if len(xpos) > 0 and len(xneg) > 0:
        rxpos=xpos[::-1]

        half=len(xneg) // 2
        xneg=xneg[half:] + xneg[:half]
        yneg=yneg[half:] + yneg[:half]
        rxneg=xneg[::-1]
        rypos=[0.0]*len(xpos)
        ryneg=[0.0]*len(xneg)
        xpos.extend(rxpos)
        ypos.extend(rypos)
        xneg.extend(rxneg)
        yneg.extend(ryneg)

    return xpos,ypos,xneg,yneg


def _zijderveld_points(frame):
    # Copy before reversing axes so plotting never changes the measured vectors.
    points = frame[["NRM_x", "NRM_y", "NRM_z"]].to_numpy(dtype=float, copy=True)
    points[:, 1:] *= -1
    return points


def _arrow(points):
    if len(points) < 2 or not np.isfinite(points).all():
        return None, None
    center = points.mean(axis=0)
    try:
        pca = PCA(n_components=1)
        pca.fit(points)
    except (ValueError, np.linalg.LinAlgError):
        return None, None
    offset = pca.components_[0] * np.linalg.norm(points - center, axis=1).max()
    start, end = center - offset, center + offset
    if np.linalg.norm(points[0] - start) < np.linalg.norm(points[0] - end):
        return start, end
    return end, start


class Specimen(model.Specimen):
    def change_temp(self, specimeninfor, redofile=None, lowerTemp=None, upperTemp=None):
        super().change_temp(specimeninfor, redofile, lowerTemp, upperTemp)
        self._zplot_figure = self._eqplot_figure = None
        if not hasattr(self, "Zplotdata"):
            self.Zplotdata = _zijderveld_points(self.IZZI)
        points = self.Zplotdatarange = _zijderveld_points(self.IZZIintemprange)
        self.Varrow_point, self.Vtext_point = _arrow(points[:, [0, 1]])
        self.Harrow_point, self.Htext_point = _arrow(points[:, [0, 2]])

    # Standalone figures are created only for callers using the legacy attributes.
    # Figures drawn into caller-owned axes stay with the canvas.
    @property
    def zplot(self):
        if self._zplot_figure is None:
            self._zplot()
        return self._zplot_figure

    @property
    def eqplot(self):
        if self._eqplot_figure is None:
            self._eqplot()
        return self._eqplot_figure

    def _zplot(self,ax=None,Iunit=MAGNETIZATION_UNIT,
               markersize=8,
               linewidth=0.7,
               linestyle='-'):
        standalone=ax is None
        if standalone:
            fig,ax=upt.subplots(figsize=get_default_figsize(),ncols=1,nrows=1,share=False)
            plt.close(fig)
        else:
            fig=ax.figure
        #---------------------------------------------------------------
        ax.plot(self.Zplotdata[:,0],self.Zplotdata[:,1],
                color='black',linestyle=linestyle,marker='o',markerfacecolor='black',markeredgecolor='black',markersize=markersize,linewidth=linewidth,
                label='N')
        ax.plot(self.Zplotdata[:,0],self.Zplotdata[:,2],
                color='black',linestyle=linestyle,marker='o',markerfacecolor='white',markeredgecolor='black',markersize=markersize,linewidth=linewidth,
                label='UP')
        selected=[]
        arrows=[]
        for color in ('#E45F2B','#2A88FA'):
            selected.append(ax.plot([],[],'o',markerfacecolor='none',markeredgecolor=color,
                                    markersize=markersize,markeredgewidth=0.8)[0])
            arrows.append(ax.annotate("",xy=(0,0),xytext=(0,0),
                arrowprops=dict(arrowstyle='simple',mutation_scale=5,
                                linewidth=linewidth,color=color,alpha=0.5),
                annotation_clip=False))
        ax.plot(0,0,alpha=0)

        def update_range():
            points=self.Zplotdatarange
            directions=((self.Varrow_point,self.Vtext_point),(self.Harrow_point,self.Htext_point))
            for column,(line,arrow,(tip,tail)) in enumerate(zip(selected,arrows,directions),1):
                line.set_data(points[:,0],points[:,column])
                visible=tip is not None and tail is not None and np.isfinite([tip,tail]).all()
                arrow.set_visible(bool(visible))
                if visible:
                    arrow.xy=tip
                    arrow.set_position(tail)

        update_range()
        steps=[]
        steps.append(ax.text(np.array(self.Zplotdata)[0,0],
                                np.array(self.Zplotdata)[0,1],
                                'NRM',
                                ha='center',va='center',color='gray',fontsize=12,))#fontsize=6
        if len(self.alltemps) > 5:
            INDIC=np.arange(1,len(self.alltemps),int(len(self.alltemps)/5))
        else:
            INDIC=np.arange(1,len(self.alltemps),1)
        for t in range(len(INDIC)):
            steps.append(ax.text(np.array(self.Zplotdata)[INDIC[t],0],
                                np.array(self.Zplotdata)[INDIC[t],1],
                                str(int(self.alltemps[INDIC[t]])),
                                ha='center',va='center',color='gray',fontsize=12,))#,fontsize=6

        maxX=np.max(np.maximum(0,self.Zplotdata[:,0]))
        maxY=np.max(np.maximum(0,np.maximum(self.Zplotdata[:,1],self.Zplotdata[:,2])))
        maxall=max(maxX,maxY)
        minX=np.min(np.minimum(0,self.Zplotdata[:,0]))
        minY=np.min(np.minimum(0,np.minimum(self.Zplotdata[:,1],self.Zplotdata[:,2])))
        minall=min(minX,minY)
        tick_step=calculate_nice_tick_step(minall,maxall)
        realrange=[minall-tick_step,maxall+1.5*tick_step]


        xvisrange=[minX-tick_step,maxX+tick_step]
        yvisrange=[minY-tick_step,maxY+tick_step]

        setup_partial_axis(ax,x_full_range=realrange,y_full_range=realrange,
                            x_visible_range=xvisrange,y_visible_range=yvisrange)
        ax.xaxis.set_major_locator(MultipleLocator(tick_step))
        ax.yaxis.set_major_locator(MultipleLocator(tick_step))
        max_exp=int(np.floor(np.log10(tick_step)))

        ax.format(facecolor='none',
                grid=False,xloc='zero',yloc='zero',tickminor=False,ticklabelsize=12)#,ticklabelsize=6
        if abs(max_exp) >= 2:
            ax.xaxis.set_major_formatter(precision_formatter(ax,'x',max_exp))
            ax.yaxis.set_major_formatter(precision_formatter(ax,'y',max_exp))

        scale = r'\times 10^{%d}\,' % max_exp if abs(max_exp) >= 2 else ''
        unit = r'($%s\mathrm{%s}$)' % (scale, Iunit.strip('$'))
        ax.text(0,yvisrange[1]+tick_step*0.15,'N ● UP ○ ' + unit,ha='center',va='bottom',fontsize=14,clip_on=False)
        ax.text(xvisrange[1]+tick_step*0.3,-tick_step*0.15,'E ' + unit,va='center',fontsize=14,rotation=270,clip_on=False)
        texts,patches=adjust_text(steps,ax=ax,time_lim=0.1)
        if standalone:
            self._zplot_figure=fig
        return update_range


    def _eqplot(self,dec=None,inc=None,a95=None,legendbool=True,
                    cirlabel=None,
                    circolor='k',
                    fisher=None,fisherdf=None,fishertextloc=None,
                    ax=None,
                    type=0,line=True,showticks=False,markersize=4,linewidth=1,steptext=None,
                    starlabel=None,starcolor='k',):

        # Only the default, specimen-driven view follows temperature changes.
        follow_range = all(value is None for value in (
            dec, inc, a95, fisher, fisherdf, fishertextloc, starlabel
        ))
        if dec is None and self.dec_range is not None:
            dec=self.dec_range
        if inc is None and self.inc_range is not None:
            inc=self.inc_range

        if fisher is None:
            fisher=(self.fisher_dec is not None and self.fisher_inc is not None)

        if dec is not None:
            if isinstance(dec,(int,float)):
                dec=[dec]
            elif not isinstance(dec,list):
                dec=list(dec)
        if inc is not None:
            if isinstance(inc,(int,float)):
                inc=[inc]
            elif not isinstance(inc,list):
                inc=list(inc)

        if a95 is not None:
            if isinstance(a95,(int,float)):
                a95=[a95]
            elif not isinstance(a95,list):
                a95=list(a95)
        standalone=ax is None
        if standalone:
            fig,ax=upt.subplots(figsize=get_default_figsize(),
            top='1.3cm',
            bottom='0.8cm',
            right='0.5cm',
            left='0.5cm',
            ncols=1,nrows=1,share=False,proj="polar",)
            plt.close(fig)
        else:
            fig=ax.figure
        marker = dict(markeredgecolor=circolor, markersize=markersize,
                      zorder=100, clip_on=False)
        downc, = ax.plot([], [], 'o', markerfacecolor=circolor, label='Down', **marker)
        upc, = ax.plot([], [], 'o', markerfacecolor='w', label='Up', **marker)
        path = ax.plot([], [], 'k--', linewidth=linewidth)[0] if line else None

        def update_directions(declination, inclination):
            if declination is None or inclination is None:
                declination = inclination = []
            theta = np.radians(declination)
            radius = EqualArea(inclination)
            for points, mask in ((downc, np.asarray(inclination) >= 0),
                                 (upc, np.asarray(inclination) < 0)):
                points.set_data(theta[mask], radius[mask])
            if path is not None:
                path.set_data(theta, radius)

        update_directions(dec, inc)
        star = None
        regions = []

        def update_fisher(mean_dec, mean_inc, alpha):
            nonlocal star
            valid = (mean_dec is not None and mean_inc is not None
                     and np.isfinite([mean_dec, mean_inc]).all())
            if valid:
                if star is None:
                    star = ax.scatter(0, 0, marker='*', edgecolors=starcolor,
                                      s=(markersize+3)**2, linewidths=0.2,
                                      clip_on=False, zorder=10001)
                star.set_offsets([[np.radians(mean_dec), EqualArea(mean_inc)]])
                star.set_facecolor('w' if mean_inc < 0 else starcolor)
                star.set_label('Fisher Mean Up' if mean_inc < 0 else 'Fisher Mean Down')
            if star is not None:
                star.set_visible(valid)

            if valid and alpha is not None and np.isfinite(alpha) and alpha > 0:
                if not regions:
                    for _ in range(2):
                        regions.append(ax.fill([], [], color='gray', alpha=0.5,
                                               zorder=10000)[0])
                xp, yp, xn, yn = alphacirc(mean_dec, mean_inc, alpha)
                for region, x, y in zip(regions, (xp, xn), (yp, yn)):
                    region.set_visible(bool(len(x)))
                    if len(x):
                        region.set_xy(np.column_stack((x, y)))
            else:
                for region in regions:
                    region.set_visible(False)

        if type == 0:
            angles=[0,90,180,270]
            angle_ranges=[(10,100,10)] + [(10,90,10)]*3
            symbols=[]
            for i,(angle,(start,end,step)) in enumerate(zip(angles,angle_ranges)):
                Xsym,Ysym=[],[]
                for Pl in range(start,end,step):
                    ix=EqualArea(Pl)
                    # if angle == 0:
                    #     print(ix)
                    Xsym.append(np.radians(angle))
                    Ysym.append(ix)
                symbol=ax.plot(Xsym,Ysym,marker='+',color='gray',markersize=markersize+2,linestyle='None')
                symbols.append(symbol)
            list1=None
            list2=None
            grid=False
            ax.set_rticks([])
        elif type == 1:
            list1=[EqualArea(x) for x in range(10,90,20)]
            if showticks:
                list2=[str(x) for x in range(10,90,20)]
            else:
                list2="null"
            grid=True

        if a95 is not None:
            for i,a95_value in enumerate(a95):
                if a95_value is not None:
                    dec_i=dec[i]
                    inc_i=inc[i]

                    xpos,ypos,xneg,yneg=alphacirc(dec_i,inc_i,alpha=a95_value)

                    try:
                        ax.plot(xpos,ypos,'k-',linewidth=0.5,alpha=0.7)
                    except:
                        pass
                    try:

                        ax.plot(xneg,yneg,'k-',linewidth=0.5,alpha=0.7)
                    except:
                        pass
        if fisher:
            if fisherdf is not None:
                fisherresualt=fisherdf
                try:
                    dec_f,inc_f,alpha95=fisherresualt.specimen_dec[0],fisherresualt.specimen_inc[0],fisherresualt.specimen_alpha95[0]
                except:
                    dec_f,inc_f,alpha95=fisherresualt.dec[0],fisherresualt.inc[0],fisherresualt.alpha95[0]
            elif self.fisher_dec is not None and self.fisher_inc is not None:
                dec_f=self.fisher_dec
                inc_f=self.fisher_inc
                alpha95=self.a95 if self.a95 is not None else 0
            else:
                try:
                    fisherresualt =fisher_mean(dec,inc)
                    dec_f,inc_f,alpha95=fisherresualt.dec[0],fisherresualt.inc[0],fisherresualt.alpha95[0]
                except:
                    dec_f,inc_f,alpha95=None,None,None
            update_fisher(dec_f, inc_f, alpha95)
            if starlabel is not None and star is not None:
                ax.legend(handles=[star], label=starlabel, loc="upper center",
                          bbox_to_anchor=(0.5, 1), bbox_transform=fig.transFigure,
                          ncols=2, frame=False)

            if fishertextloc is None:
                textf=False
            elif fishertextloc == 't':
                textf=True
                textx=0.5
                texty=0.8
            elif fishertextloc == 'b':
                textf=True
                textx=0.5
                texty=0.2
            elif fishertextloc == 'l':
                textf=True
                textx=0.2
                texty=0.5
            elif fishertextloc == 'r':
                textf=True
                textx=0.8
                texty=0.5
            else:
                textf=False
            if textf:
                nt='n='+str(int(fisherresualt.n.values))
                Dt='D='+str(round(float(fisherresualt.dec.values),2))
                It='I='+str(round(float(fisherresualt.inc.values),2))
                a95t='α_{95}='+str(round(float(fisherresualt.alpha95.values),2))
                kt='κ='+str(round(float(fisherresualt.k.values),2))
                alltext= r'${}${}${}${}${}${}${}${}${}$'.format(nt,'\n',Dt,'\n',It,'\n',a95t,'\n',kt)
                alltextP=ax.text(textx,texty,alltext,ha='center',va='center',color='k',fontsize=12,transform=ax.transAxes,clip_on=False)
                alltextP.set_bbox(dict(facecolor='w',linewidth=0,alpha=0.5,pad=0))
            else:
                pass
        else:
            pass
        downl=ax.scatter(0,100,marker='o',markersize=markersize+10,color='k',edgecolor='k',label='Down')
        upperl=ax.scatter(0,100,marker='o',markersize=markersize+10,color='w',edgecolor='k',label='Up')

        if cirlabel is not None:
            llegend=ax.legend(handles=[downc,upc],label=cirlabel,loc="upper center",bbox_to_anchor=(0.5,1),bbox_transform=fig.transFigure,ncols=2,frameon=False)
        else:
            if legendbool:
                plegend=ax.legend(handles=[downl,upperl],loc="upper center",bbox_to_anchor=(0.5,1),bbox_transform=fig.transFigure,ncols=2,frameon=False)
            else:
                pass
        ax.format(
            thetadir=-1,
            thetalines=90,
            theta0="N",
            rlim=(90.,0.),
            grid=grid,
            rlines=list1,
            rformatter=list2,
        )

        if standalone:
            self._eqplot_figure=fig
        elif follow_range:
            def update():
                update_directions(self.dec_range, self.inc_range)
                update_fisher(self.fisher_dec, self.fisher_inc, self.a95)

            return update


class Resetspecimen(model.Resetspecimen):
    _Rresetplot_figure = _R1R2MTchange_figure = None

    def REchange_temp(self, lowerTemp, upperTemp):
        super().REchange_temp(lowerTemp, upperTemp)
        self._Rresetplot_figure = self._R1R2MTchange_figure = None

    @property
    def R1zplot(self):
        return self.specimen1.zplot

    @property
    def R2zplot(self):
        return self.specimen2.zplot

    @property
    def R1eqplot(self):
        return self.specimen1.eqplot

    @property
    def R2eqplot(self):
        return self.specimen2.eqplot

    @property
    def Rresetplot(self):
        if self._Rresetplot_figure is None:
            self._resetplot()
        return self._Rresetplot_figure

    @property
    def R1R2MTchange(self):
        if self._R1R2MTchange_figure is None:
            self._MTchangeplot()
        return self._R1R2MTchange_figure

    def _resetplot(self,
                    ax=None,
                    IZZImarker='o',
                    ZIcolor='#00FF00',
                    linestyle='-',
                    marksize=6,
                    pcalinestyle='--',
                    pcalinewidth=1,
                    pcaalpha=0.5,
                    pcacolor='#000000',
                    # abc_I=True,
                    # abcloc_I="l",
                    xlabel="CoRM\\;unblock",
                    normalize=False,
                    araiunit=MAGNETIZATION_UNIT,
                    ):


        standalone=ax is None
        if standalone:
            fig,ax=upt.subplots(figsize=get_default_figsize(),ncols=1,nrows=1,share=False)
            plt.close(fig)
        else:
            fig=ax.figure
        ax.plot(self.reset_arai_x,self.reset_arai_y,color='k',marker=IZZImarker,markersize=marksize,linestyle=linestyle,markerfacecolor='w',markeredgecolor='black',label='Not Used',clip_on=False)

        zi_plot=ax.plot(self.select_reset_arai_x,self.select_reset_arai_y,color='k',marker=IZZImarker,markersize=marksize,
                            markerfacecolor=ZIcolor,linestyle='none',markeredgecolor='black',label='Z step',zorder=10,clip_on=False)
        # addpoint=ax.plot(self.R2Mchange[0],0,'ko',markersize=marksize,markerfacecolor='w',zorder=15)
        last_x=float(self.reset_arai_x.iloc[-1]) if hasattr(self.reset_arai_x,'iloc') else float(self.reset_arai_x[-1])
        last_y=float(self.reset_arai_y.iloc[-1]) if hasattr(self.reset_arai_y,'iloc') else float(self.reset_arai_y[-1])
        # addpoint2=ax.plot(last_x,last_y,'ko',markersize=marksize,markerfacecolor='w',zorder=15)

        r2_first=float(self.R2Mchange.iloc[0]) if hasattr(self.R2Mchange,'iloc') else float(self.R2Mchange[0])
        ax.plot([r2_first,last_x],[0,last_y],color='k',marker=IZZImarker,markersize=marksize,linestyle=linestyle,markerfacecolor='w',markeredgecolor='black',zorder=9,clip_on=False)
        fit_line=ax.plot([],[],pcalinestyle,alpha=pcaalpha,linewidth=pcalinewidth,
                         color=pcacolor,zorder=10)[0]

        def update_range():
            zi_plot[0].set_data(self.select_reset_arai_x,self.select_reset_arai_y)
            fit_line.set_visible(self.kline is not None)
            if self.kline is not None:
                fit_line.set_data(self.kline[:,0],self.kline[:,1])
            else:
                fit_line.set_data([],[])

        update_range()
        tempstext=[]
        for i,temp in enumerate(self.alltemps):
            if i > 0:
                tempstext.append(
                    ax.text(self.reset_arai_x[i],self.reset_arai_y[i],str(int(temp)),color='gray')#,fontsize=6
                    )

        # B_anc_sigma=self.B_anc_sigma
        # B_anc_up=self.Banc_PCA+2*B_anc_sigma
        # B_anc_down=self.Banc_PCA-2*B_anc_sigma
        # if Btextsigma:
        #     Btext= r'{}{:.2f}{}{:.2f}{}{}'.format('$B_{anc}=$',self.Banc_PCA,'$±$',2*B_anc_sigma,'$μT$','\n',
        #                                                     )
        # else:
        #     Btext= r'{}{:.2f}$_{{{:.2f}}}^{{{:.2f}}}$ {}{}'.format('$B_{anc}=$',self.Banc_PCA,B_anc_down,B_anc_up,'$μT$','\n',
        #                                                     )
        # BBtext=Btext
        # ax.text(0.98,0.98,BBtext,ha='right',va='top',transform=ax.transAxes)
        #axname='Specimen: '+self.specimen_name+'  '+self.comment+'  '+self.quality
        ax.ticklabel_format(style='plain')
        if normalize:
            xlabeltext='NRM/NRM$_0$'
            ylabeltext='pTRM/NRM$_0$'
        else:
            x_vals=np.asarray(self.reset_arai_x,dtype=float)
            try:
                r2_first=float(self.R2Mchange.iloc[0])
            except Exception:
                r2_first=float(self.R2Mchange[0]) if len(self.R2Mchange) > 0 else 0.0
            combined_x=np.concatenate((x_vals,[r2_first])) if x_vals.size else np.array([r2_first])
            x_max=np.nanmax(combined_x)

            y_vals=np.asarray(self.reset_arai_y,dtype=float)
            y_max=np.nanmax(y_vals) if y_vals.size else 0.0
            # x_max=max(self.reset_arai_x)
            # y_max=max(self.reset_arai_y)

            x_exp=int(np.floor(np.log10(x_max))) if x_max > 0 else 0
            y_exp=int(np.floor(np.log10(y_max))) if y_max > 0 else 0
            expThreshold=2
            if abs(x_exp) >= expThreshold:
                xlabeltext=r'$\mathrm{%s\;(\times 10^{%d} %s)}$' % (xlabel,x_exp,araiunit)
            else:
                xlabeltext=r'$\mathrm{%s\;(%s)}$' % (xlabel,araiunit)

            if abs(y_exp) >= expThreshold:
                ylabeltext=r'$\mathrm{NRM\;remaining\;(\times 10^{%d} %s)}$' % (y_exp,araiunit)
            else:
                ylabeltext=r'$\mathrm{NRM\;remaining\;(%s)}$' % araiunit
            # if abs(x_exp) >= expThreshold:
            #     xlabeltext=r'$\mathrm{%s\;(\times 10^{%d} Am^2)}$' % (xlabel,x_exp)
            # else:
            #     xlabeltext=r'$\mathrm{%s\;(Am^2)}$' % xlabel

            # if abs(y_exp) >= expThreshold:
            #     ylabeltext=r'$\mathrm{NRM\;remaining\;(\times 10^{%d} Am^2)}$' % y_exp
            # else:
            #     ylabeltext=r'$\mathrm{NRM\;remaining\;(Am^2)}$'
        if not normalize and (abs(x_exp) >= expThreshold or abs(y_exp) >= expThreshold):
            if abs(x_exp) >= expThreshold:
                ax.xaxis.set_major_formatter(precision_formatter(ax,'x',x_exp))
            if abs(y_exp) >= expThreshold:
                ax.yaxis.set_major_formatter(precision_formatter(ax,'y',y_exp))


        ax.format(
            grid=False,
            xlim=(0,x_max*1.1),ylim=(0,y_max*1.1),
            xlabel=xlabeltext,ylabel=ylabeltext,
            ticklabelsize=16,
            labelsize=18,
            # abc=abc_I,
            # abcloc=abcloc_I,
            # xformatter="sci",
            # yformatter="sci",

        )

        texts,patches=adjust_text(tempstext,ax=ax,time_lim=0.1)
        if standalone:
            self._Rresetplot_figure=fig
        return update_range
    def _MTchangeplot(self,ax=None,
                      MTunit=MAGNETIZATION_UNIT,
                      R1color='#0000FF',
                      R2color='#FF0000',
                      R1marker='o',
                      R1linestyle='-',
                      R1linewidth=1,
                      R1marksize=6,
                      R2marker='o',
                      R2linestyle='-',
                      R2linewidth=1,
                      R2marksize=6,
                      ):
        standalone=ax is None
        if standalone:
            fig,ax=upt.subplots(figsize=get_default_figsize(),ncols=1,nrows=1,share=False)
            plt.close(fig)
        else:
            fig=ax.figure
        max_value=np.max([np.max(self.reset_arai_y),np.max(self.R2Mchange)])
        # ox=ax.alty(ylim=(0,max_value*1.1),label='pTRM/NRM$_0$')
        temprange=self.alltemps[self.unitempbool].astype(int)
        ax.plot(self.alltemps,self.reset_arai_y,
                marker=R1marker,linestyle=R1linestyle,
                color='k',
                linewidth=R1linewidth,markersize=R1marksize
                ,markerfacecolor='w',
                markeredgecolor='black',
                zorder=0,
                clip_on=False)
        ax.plot(self.alltemps,self.R2Mchange,
                marker=R2marker,linestyle=R2linestyle,linewidth=R2linewidth,markersize=R2marksize
                ,color='k',
                markerfacecolor='w',markeredgecolor='black',zorder=0,clip_on=False)
        ub1=ax.plot(temprange,self.select_reset_arai_y,
                    markerfacecolor=R1color,color='k',
                    marker=R1marker,linestyle=R1linestyle,linewidth=R1linewidth,markersize=R1marksize,
                    markeredgecolor='black',zorder=10,label='NRM remaining',clip_on=False)
        ub2=ax.plot(temprange,self.select_R2Mchange,color='k',
                    marker=R2marker,linestyle=R2linestyle,linewidth=R2linewidth,markersize=R2marksize,
                    markerfacecolor=R2color,
                    markeredgecolor='black',zorder=10,label='CoRM remaining',clip_on=False)

        def update_range():
            temperatures=self.alltemps[self.unitempbool].astype(int)
            ub1[0].set_data(temperatures,self.select_reset_arai_y)
            ub2[0].set_data(temperatures,self.select_R2Mchange)

        ax.legend(handles=[ub1,ub2],ncols=1,loc='ur',frameon=False)

        ax.ticklabel_format(style='plain')
        y_max= max_value
        y_exp=int(np.floor(np.log10(y_max))) if y_max > 0 else 0
        expThreshold=2
        if abs(y_exp) >= expThreshold:
            ylabeltext=r'Magnetization ($\times 10^{%d}\,\mathrm{%s}$)' % (y_exp,MTunit)
        else:
            ylabeltext=r'Magnetization ($\mathrm{%s}$)' % MTunit

        if abs(y_exp) >= expThreshold:
            ax.yaxis.set_major_formatter(precision_formatter(ax,'y',y_exp))
        ax.format(#abc='(a)',
            grid=False,
            xlabel='Temperature (°C)',
            #xlim=(0,resetdata.Maxrange*1.1),ylim=(0,resetdata.Maxrange*1.1),
            ylabel=ylabeltext,
            ticklabelsize=12,
            labelsize=14,
        )
        ax.set_xlim(left=0)
        ax.set_ylim(bottom=0)
        if standalone:
            self._R1R2MTchange_figure=fig
        return update_range
        #return ax


class Site(model.Site):
    specimen_type = Specimen


class mqpintdata(model.mqpintdata):
    site_type = Site


class Resetsite(model.Resetsite):
    specimen_type = Resetspecimen


class resetdata(model.resetdata):
    site_type = Resetsite
    round_type = mqpintdata


load_reset = resetdata.from_files
makemqPint = mqpintdata.from_measurements
makereset = resetdata.from_rounds


def colorize(value):
    if value is True:
        return '#2A88FA'
    elif value is False:
        return '#E45F2B'
    else:
        return 'black'


def adjusttemp(ax,temp,x,y,step,tempstext=[],):
    tempstext.append(ax.text(np.array(x)[0],
                                np.array(y)[0],
                                'NRM',
                                ha='center',va='center',color='gray'))#,fontsize=6
    if len(temp) > step:
        INDIC=np.arange(1,len(temp),int(len(temp)/step))
    else:
        INDIC=np.arange(1,len(temp),1)
    for t in range(len(INDIC)):
        if t > 0:
            tempstext.append(ax.text(np.array(x)[INDIC[t]],
                                np.array(y)[INDIC[t]],
                                str(int(temp[INDIC[t]])),
                                ha='center',va='center',color='gray'))#,fontsize=6
    return tempstext

def calculate_nice_tick_step(data_min,data_max,density=0.5):
    data_range=max(data_max - data_min,1e-10)
    magnitude=10 ** np.floor(np.log10(data_range))
    normalized_range=data_range/magnitude
    if normalized_range < 1.5:
        step=0.25*magnitude/density
    elif normalized_range < 3:
        step=0.5*magnitude/density
    elif normalized_range < 7:
        step=1.0*magnitude/density
    else:
        step=2.5*magnitude/density
    min_ticks=4
    if (data_max - data_min)/step < min_ticks:
        step /= 2

    return step
def setup_partial_axis(ax,x_full_range=None,y_full_range=None,x_visible_range=None,y_visible_range=None):

    if x_full_range is not None:
        ax.set_xlim(x_full_range)
        if x_visible_range is not None:
            class XPartialLocator(ticker.MaxNLocator):
                def __call__(self):
                    ticks=super().__call__()
                    return [t for t in ticks if x_visible_range[0] <= t <= x_visible_range[1]]
            ax.xaxis.set_major_locator(XPartialLocator())
            ax.spines['bottom'].set_bounds(x_visible_range[0],x_visible_range[1])

    if y_full_range is not None:

        ax.set_ylim(y_full_range)
        if y_visible_range is not None:
            class YPartialLocator(ticker.MaxNLocator):
                def __call__(self):
                    ticks=super().__call__()
                    return [t for t in ticks if y_visible_range[0] <= t <= y_visible_range[1]]
            ax.yaxis.set_major_locator(YPartialLocator())
            ax.spines['left'].set_bounds(y_visible_range[0],y_visible_range[1])
    return ax
