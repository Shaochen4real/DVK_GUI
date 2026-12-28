"""RESET specimen and site calculations. No plotting backend or Qt is required."""

import numpy as np
import pandas as pd

if __package__:
    from . import data_read_convert as drc, spdipr
    from .numpy_utils import linregress
else:  # The desktop entry point also supports top-level imports from src.
    import data_read_convert as drc
    import spdipr
    from numpy_utils import linregress


def fisher_mean(dec=None,inc=None,di_block=None,unit_vector=True):

    if di_block is None:
        if dec is None or inc is None:
            raise ValueError("Must provide either di_block or both dec and inc")
        di_block=[]
        if unit_vector:
            for n in range(len(dec)):
                di_block.append([dec[n],inc[n],1.0])
        else:
            for n in range(len(dec)):
                di_block.append([dec[n],inc[n]])
    N=len(di_block)
    fpars={}
    if N < 2:
        return pd.DataFrame({'dec': [di_block[0][0]],
                'inc': [di_block[0][1]],
                'n': [1],
                'r': [1],
                'k': [np.inf],
                'alpha95': [0],
                'csd': [0]})
    X=[]
    for direction in di_block:
        cart_coords=drc.dir2cart(direction)
        X.append(cart_coords)
    X=np.array(X)

    Xbar=X.sum(axis=0)

    R=np.linalg.norm(Xbar)
    Xbar=Xbar/R
    direction=drc.cart2dir(Xbar)
    try:
        fpars["dec"]=direction[0][0]
        fpars["inc"]=direction[0][1]
    except:
        fpars["dec"]=direction[0]
        fpars["inc"]=direction[1]
    fpars["n"]=N
    fpars["r"]=R

    if N != R:
        k=(N - 1.)/(N - R)
        fpars["k"]=k
        csd=81./np.sqrt(k)
    else:
        fpars['k']=np.inf
        csd=0.

    b=20.**(1./(N - 1.)) - 1
    a=1 - b*(N - R)/R
    if a < -1:
        a=-1
    a95=np.degrees(np.arccos(a))
    fpars["alpha95"]=a95
    fpars["csd"]=csd
    if a < 0:
        fpars["alpha95"]=180.0

    return pd.DataFrame(fpars,index=[0])


class Specimen:
    scat_beta = spdipr.DEFAULT_SCAT_BETA

    def __init__(self,specimenMAGICdata,specimeninfor,redofile=None,plotNorm=False):
        specimenMAGICdata.iloc[:,3:13]=specimenMAGICdata.iloc[:,3:13]*10**(-3)
        self.data=specimenMAGICdata
        try:
            self.specimeninfor=specimeninfor.dropna(subset=['int_abs']).reset_index(drop=True)
        except:
            self.specimeninfor=None
        try:
            self.anisoinfor=specimeninfor.dropna(subset=['aniso_s']).reset_index(drop=True)
        except:
            pass
        self.specimen_name=specimenMAGICdata.specimen.iloc[0]
        #-------------------------------
        #first,convert the data into the format
        self.lab_B=self.data.B_lab.iloc[0]#*1e6
        self.NRM0=self.data.NRM.iloc[0]
        if not np.isfinite(self.NRM0) or self.NRM0 == 0:
            raise ValueError(f"{self.specimen_name}: initial NRM must be finite and nonzero")
        self.pTRMmax=max(self.data.PTRM)
        self.alltemps=self.data.temp_step.unique()
        self.NRM_dec=self.data.NRM_dec
        self.NRM_inc=self.data.NRM_inc
        #raw data
        self.IZZI=self.data[(self.data.steptype=='IZ')|(self.data.steptype=='ZI')]
        self.IZ=self.data[self.data.steptype=='IZ']
        self.ZI=self.data[self.data.steptype=='ZI']
        self.Pcheck=self.data[self.data.steptype=='P']
        self.Tdata=self.data[self.data.steptype=='T']
        self.ptrm_baseline=self.IZZI.loc[self.IZZI.temp_step.isin(self.Pcheck.baseline_temp),:]
        self.plotNorm=plotNorm
        self.mad_anc=None
        self.mad_free=None
        self.dang=None
        self.f=None
        self.fvds=None
        self.frac=None
        self.g=None
        self.g_lim=None
        self.gap_max=None
        self.q=None
        self.k=None
        self.k_prime=None
        self.scat=None
        self.vds=None
        self.partial_vds=None
        self.zdata=None
        self.zdata_all=None
        self.zdata_all_temps=None
        self.zdata_start_index=0
        self.zdata_end_index=0


        self.dec_all=None
        self.inc_all=None

        self.dec_range=None
        self.inc_range=None

        if 'NRM_x' in self.IZZI.columns and 'NRM_y' in self.IZZI.columns and 'NRM_z' in self.IZZI.columns:
            self.zdata_all=np.array([
                self.IZZI.NRM_x/self.NRM0,
                self.IZZI.NRM_y/self.NRM0,
                self.IZZI.NRM_z/self.NRM0
            ],dtype=float).T
            self.zdata_all_temps=np.array(self.IZZI.temp_step,dtype=float)

            directions_all=drc.cart2dir(self.zdata_all)
            self.dec_all=directions_all[:,0]
            self.inc_all=directions_all[:,1]

        if plotNorm:
            self.IZZIxydata=np.array([self.IZZI.PTRM/self.NRM0,self.IZZI.NRM/self.NRM0],dtype=float).T
            self.IZxydata=np.array([self.IZ.PTRM/self.NRM0,self.IZ.NRM/self.NRM0],dtype=float).T
            self.ZIxydata=np.array([self.ZI.PTRM/self.NRM0,self.ZI.NRM/self.NRM0],dtype=float).T
            self.Pcheckxydata=np.array([self.Pcheck.PTRM/self.NRM0,self.Pcheck.NRM/self.NRM0],dtype=float).T
            self.Txydata=np.array([self.Tdata.PTRM/self.NRM0,self.Tdata.NRM/self.NRM0],dtype=float).T
        else:
            self.IZZIxydata=np.array([self.IZZI.PTRM,self.IZZI.NRM],dtype=float).T
            self.IZxydata=np.array([self.IZ.PTRM,self.IZ.NRM],dtype=float).T
            self.ZIxydata=np.array([self.ZI.PTRM,self.ZI.NRM],dtype=float).T
            self.Pcheckxydata=np.array([self.Pcheck.PTRM,self.Pcheck.NRM],dtype=float).T
            self.Txydata=np.array([self.Tdata.PTRM,self.Tdata.NRM],dtype=float).T


        self.change_temp(specimeninfor,redofile=redofile)

        self.comment=''
        self.quality=''

    def change_temp(self,specimeninfor,redofile=None,lowerTemp=None,upperTemp=None):

        if lowerTemp is None or upperTemp is None:
            if redofile is None:
                lowerTemp=self.IZZI.temp_step.min()
                upperTemp=self.IZZI.temp_step.max()
            else:
                self.redo=pd.read_csv(redofile,sep=r"\s+",header=None)
                rows=self.redo.loc[self.redo[0]==self.specimen_name]
                if rows.empty:
                    if hasattr(self,'lowerTemp'):
                        return
                    lowerTemp=self.IZZI.temp_step.min()
                    upperTemp=self.IZZI.temp_step.max()
                else:
                    lowerTemp=float(rows[1].iloc[0])-273
                    upperTemp=float(rows[2].iloc[0])-273
        lowerTemp,upperTemp=float(lowerTemp),float(upperTemp)
        steps=np.asarray(self.IZZI.temp_step)
        selected=(steps>=lowerTemp)&(steps<=upperTemp)
        if not np.isfinite([lowerTemp,upperTemp]).all() or np.unique(steps[selected]).size < 2:
            raise ValueError(f"{self.specimen_name}: select at least two distinct finite temperature steps")
        else:
            self.lowerTemp,self.upperTemp=lowerTemp,upperTemp
            self.IZZItempbool=selected
            self.IZtempbool=(np.array(self.IZ.temp_step)>=self.lowerTemp)&(np.array(self.IZ.temp_step)<=self.upperTemp)
            self.ZItempbool=(np.array(self.ZI.temp_step)>=self.lowerTemp)&(np.array(self.ZI.temp_step)<=self.upperTemp)
            self.Pchecktempbool=(np.array(self.Pcheck.temp_step)>=self.lowerTemp)&(np.array(self.Pcheck.temp_step)<=self.upperTemp)
            self.Ttempbool=(np.array(self.Tdata.temp_step)>=self.lowerTemp)&(np.array(self.Tdata.temp_step)<=self.upperTemp)


            self.IZZIintemprange=self.IZZI.loc[self.IZZItempbool,:].reset_index(drop=True)
            self.IZintemprange=self.IZ.loc[self.IZtempbool,:].reset_index(drop=True)
            self.ZIintemprange=self.ZI.loc[self.ZItempbool,:].reset_index(drop=True)
            self.Pcheckintemprange=self.Pcheck.loc[self.Pchecktempbool,:].reset_index(drop=True)
            self.Tintemprange=self.Tdata.loc[self.Ttempbool,:].reset_index(drop=True)
            self.IZZIxydataintemprange=self.IZZIxydata[self.IZZItempbool,:]
            self.IZxydataintemprange=self.IZxydata[self.IZtempbool,:]
            self.ZIxydataintemprange=self.ZIxydata[self.ZItempbool,:]
            self.Pcheckxydataintemprange=self.Pcheckxydata[self.Pchecktempbool,:]
            self.Txydataintemprange=self.Txydata[self.Ttempbool,:]
            x_segment=np.array(self.IZZIintemprange.PTRM,dtype=float)
            y_segment=np.array(self.IZZIintemprange.NRM,dtype=float)

            if 'NRM_x' in self.IZZIintemprange.columns and 'NRM_y' in self.IZZIintemprange.columns and 'NRM_z' in self.IZZIintemprange.columns:
                self.zdata=np.array([
                    self.IZZIintemprange.NRM_x/self.NRM0,
                    self.IZZIintemprange.NRM_y/self.NRM0,
                    self.IZZIintemprange.NRM_z/self.NRM0
                ],dtype=float).T


                directions_range=drc.cart2dir(self.zdata)
                self.dec_range=directions_range[:,0]
                self.inc_range=directions_range[:,1]

                try:
                    if len(self.dec_range) >= 2:
                        fisher_result=fisher_mean(dec=self.dec_range,inc=self.inc_range)
                        self.fisher_dec=float(fisher_result['dec'].iloc[0])
                        self.fisher_inc=float(fisher_result['inc'].iloc[0])
                        self.a95=float(fisher_result['alpha95'].iloc[0])
                    elif len(self.dec_range) == 1:
                        self.fisher_dec=float(self.dec_range[0])
                        self.fisher_inc=float(self.inc_range[0])
                        self.a95=None
                    else:
                        self.fisher_dec=None
                        self.fisher_inc=None
                        self.a95=None
                except:
                    self.fisher_dec=None
                    self.fisher_inc=None
                    self.a95=None
            else:
                self.zdata=None
                self.dec_range=None
                self.inc_range=None
                self.fisher_dec=None
                self.fisher_inc=None
                self.a95=None

            if self.zdata_all is not None and self.zdata_all_temps is not None:
                zdata_tempbool=(self.zdata_all_temps >= self.lowerTemp) & (self.zdata_all_temps <= self.upperTemp)
                indices=np.where(zdata_tempbool)[0]
                if len(indices) > 0:
                    self.zdata_start_index=indices[0]
                    self.zdata_end_index=indices[-1]
                else:
                    self.zdata_start_index=0
                    self.zdata_end_index=0

            self.kbanc=self.kbanc_sigma=self.PCAline=self.beta=None
            self.rawBanc_PCA=self.rawB_anc_sigma=None
            self.fvds=None
            self.mad_anc=self.mad_free=self.dang=None
            self.vds=self.partial_vds=self.frac=self.gap_max=None
            try:
                fit=_fit_arai(x_segment,y_segment)
                self.rawBanc_PCA,self.rawB_anc_sigma=_field_values(fit,self.lab_B)
                self.kbanc=fit['slope']
                self.kbanc_sigma=fit['sigma']
                self.beta=fit['beta']
                self.PCAline=_fit_line(fit,x_segment)
            except (ValueError,ArithmeticError,TypeError):
                pass
            self.Banc_PCA=self.rawBanc_PCA
            self.B_anc_sigma=self.rawB_anc_sigma
            _update_arai_statistics(self, x_segment, y_segment, self.IZZI.PTRM, self.IZZI.NRM)
            if len(x_segment) >= 3 and self.zdata_all is not None and len(self.zdata_all) >= 3 and self.NRM0:
                self.fvds=_optional_stat(spdipr.calculate_fvds,
                    x_segment/self.NRM0,y_segment/self.NRM0,self.zdata_all,
                    self.zdata_start_index,self.zdata_end_index)

            if self.zdata is not None and len(self.zdata) >= 3:
                temperatures=list(self.IZZIintemprange.temp_step + 273)
                args=(self.zdata.tolist(),temperatures,temperatures[0],temperatures[-1])
                mad=_optional_stat(spdipr.calculate_mad,*args)
                if mad is not None:
                    self.mad_anc=mad['MAD_Anc']
                    self.mad_free=mad['MAD_Free']
                self.dang=_optional_stat(spdipr.calculate_dang,*args)
                if self.zdata_all is not None and len(self.zdata_all) >= 3:
                    vds=_optional_stat(spdipr.compute_vds,self.zdata_all,
                        self.zdata_start_index,self.zdata_end_index)
                    if vds is not None:
                        self.vds=vds['vds']
                        self.partial_vds=vds['partial_vds']
                        self.frac=vds['FRAC']
                        self.gap_max=vds['GAP_MAX']


class Site:
    specimen_type = Specimen

    def __init__(self,site_name,single_site_infor):
        self.site_name=site_name
        self.siteinfor=single_site_infor
        self.specimens={}
        try:
            self.int_abs=single_site_infor.int_abs.dropna().reset_index(drop=True)[0]
            self.int_abs_sigma=single_site_infor.int_abs_sigma.dropna().reset_index(drop=True)[0]
        except:
            self.int_abs=None
            self.int_abs_sigma=None


    def add_specimen(self,specimen_name,specimenMAGICdata,
                     specimeninfor,specimen_criticrule=None,
                     specimen_comment=None,specimenBiCEPdata=None):

        self.specimens[specimen_name]=self.specimen_type(specimenMAGICdata,specimeninfor)
        if specimen_criticrule is not None:
            self.specimens[specimen_name].criticize(specimen_criticrule)
        else:
            pass
        if specimen_comment is not None:
            self.specimens[specimen_name].add_comment(specimen_comment)
        else:
            pass
        if specimenBiCEPdata is not None:
            self.specimens[specimen_name].add_BiCEPdata(specimenBiCEPdata)
        else:
            pass

    def __getitem__(self,keys):
        if isinstance(keys,(tuple,list)):
            if len(keys) == 1:
                specimen_name=keys[0]
                return self.specimens[specimen_name]
            else:
                new_site=Site(self.name,self.data)
                for key in keys:
                    if key in self.specimens:
                        new_site.specimens[key]=self.specimens[key]
                return new_site
        elif isinstance(keys,str):
            return self.specimens[keys]
        else:
            raise TypeError("Invalid key type")

    def __setitem__(self,keys,value):
        if isinstance(keys,(tuple,list)):
            if len(keys) == 1:
                specimen_name=keys[0]
                self.specimens[specimen_name]=value
            else:
                for key in keys:
                    if key in self.specimens:
                        self.specimens[key]=value
        elif isinstance(keys,str):
            self.specimens[keys]=value
        else:
            raise TypeError("Invalid key type")
    def __delitem__(self,keys):
        if isinstance(keys,(tuple,list)):
            if len(keys) == 1:
                specimen_name=keys[0]
                if specimen_name in self.specimens:
                    del self.specimens[specimen_name]
                else:
                    raise KeyError(f"Specimen '{specimen_name}' not found")
            else:
                for key in keys:
                    if key in self.specimens:
                        del self.specimens[key]
        elif isinstance(keys,str):
            if keys in self.specimens:
                del self.specimens[keys]
            else:
                raise KeyError(f"Specimen '{keys}' not found")
        else:
            raise TypeError("Invalid key type")
    def siteslist(self):
        return [self.site_name]
    def specimenslist(self):
        return list(self.specimens.keys())


class mqpintdata:
    site_type = Site

    @classmethod
    def from_measurements(cls, araidf, inforlist, sitelist=None, specimenlist=None,
                          BiCEPpath=None, BiCEPkey='', commentxlsx=None):
        """Build one experimental round from converted measurement tables."""
        if sitelist is not None:
            araidf = araidf[araidf.site.isin(sitelist)]
            if specimenlist is not None:
                araidf = araidf[araidf.specimen.isin(specimenlist)]
        return cls(araidf.reset_index(drop=True), inforlist, BiCEPpath=BiCEPpath,
                   BiCEPkey=BiCEPkey, commentxlsx=commentxlsx)

    def __init__(self,magicdf=None,inforlist=None,
                 BiCEPpath=None,BiCEPkey='',commentxlsx=None):

        self.sites={}
        self.load_data(magicdf,inforlist)
        self._is_selection=False
        self._selected_sites=None
    def load_data(self,magicdf,inforlist,
                  BiCEPpath=None,BiCEPkey='',commentxlsx=None):

        def is_empty_inforlist(inforlist):
            if inforlist is None:
                return True
            if isinstance(inforlist,pd.DataFrame):
                return inforlist.empty
            if isinstance(inforlist,(list,tuple)):
                if len(inforlist) == 0:
                    return True

                for item in inforlist:
                    if isinstance(item,pd.DataFrame) and not item.empty:
                        return False
                return True
            return False

        if is_empty_inforlist(inforlist):
            criticrule=None
            specimen_criticrule=None
            site_criticrule=None
            siteinfor=None
            specimeninfor=None
        elif inforlist is None or len(inforlist) < 3 or inforlist[2] is None:
            criticrule=None
            specimen_criticrule=None
            site_criticrule=None

            if inforlist is None or len(inforlist) < 2:
                siteinfor=pd.DataFrame()
                specimeninfor=pd.DataFrame()
            else:
                siteinfor=inforlist[0] if not (isinstance(inforlist[0],pd.DataFrame) and inforlist[0].empty) else None
                specimeninfor=inforlist[1] if not (isinstance(inforlist[1],pd.DataFrame) and inforlist[1].empty) else None
        elif isinstance(inforlist[2],pd.DataFrame):
            if inforlist[2].empty:
                criticrule=None
                specimen_criticrule=None
                site_criticrule=None
            else:
                criticrule=inforlist[2]
                specimen_criticrule=criticrule.loc[criticrule.loc[:,'table_column'].str.split('.',expand=True).values[:,0]=='specimens',:]
                site_criticrule=criticrule.loc[
                    criticrule.loc[:,'table_column'].str.split('.',expand=True).values[:,0]=='sites',:]

            siteinfor=inforlist[0] if not (isinstance(inforlist[0],pd.DataFrame) and inforlist[0].empty) else None
            specimeninfor=inforlist[1] if not (isinstance(inforlist[1],pd.DataFrame) and inforlist[1].empty) else None
        else:
            criticrule=None
            specimen_criticrule=None
            site_criticrule=None

            if inforlist is None or len(inforlist) < 2:
                siteinfor=None
                specimeninfor=None
            else:
                siteinfor=inforlist[0] if not (isinstance(inforlist[0],pd.DataFrame) and inforlist[0].empty) else None
                specimeninfor=inforlist[1] if not (isinstance(inforlist[1],pd.DataFrame) and inforlist[1].empty) else None
        if magicdf is None:
            return
        siteslist=magicdf.site.unique()
        for site_name in siteslist:

            if siteinfor is not None:
                single_siteinfor=siteinfor[siteinfor.site==site_name]
            else:
                single_siteinfor=None
            site=self.site_type(site_name,single_siteinfor)

            single_sitedata=magicdf[magicdf.site==site_name]
            specimenlist=single_sitedata.specimen.unique()
            for specimen in specimenlist:
                single_specimenData=single_sitedata[single_sitedata.specimen==specimen]

                if specimeninfor is not None:
                    single_specimeninfor=specimeninfor[specimeninfor.specimen==specimen]
                else:
                    single_specimeninfor=None
                site.add_specimen(specimen_name=specimen,specimenMAGICdata=single_specimenData,
                                  specimeninfor=single_specimeninfor,)
            self.sites[site_name]=site
    def change_temp(self,redofile=None,):
        siteslist=self.siteslist()
        for site_name in siteslist:
            site=self[site_name]
            specimenlist=site.specimenslist()
            for specimen_name in specimenlist:
                specimen=site[specimen_name]
                specimen.change_temp(self,redofile=redofile)
    def siteslist(self):
        return list(self.sites.keys())

    def __getitem__(self,keys):
        if self._is_selection and self._selected_sites:
            specimen_keys=keys
            result=type(self)()
            for site_name in self._selected_sites:
                if site_name in self.sites:
                    result.sites[site_name]=self.sites[site_name]
            if isinstance(specimen_keys,(tuple,list)) and len(specimen_keys) > 0:
                for site_name in list(result.sites.keys()):
                    site_obj=result.sites[site_name]
                    all_specimens=site_obj.specimenslist()
                    to_remove=[spec for spec in all_specimens if spec not in specimen_keys]
                    for spec_name in to_remove:
                        del site_obj.specimens[spec_name]
                    if not site_obj.specimens:
                        del result.sites[site_name]

            elif isinstance(specimen_keys,str):
                for site_name in list(result.sites.keys()):
                    site_obj=result.sites[site_name]
                    all_specimens=site_obj.specimenslist()
                    to_remove=[spec for spec in all_specimens if spec != specimen_keys]
                    for spec_name in to_remove:
                        del site_obj.specimens[spec_name]
                    if not site_obj.specimens:
                        del result.sites[site_name]

            self._is_selection=False
            self._selected_sites=None
            return result
        if isinstance(keys,(tuple,list)):
            self._is_selection=True
            self._selected_sites=[k for k in keys if k in self.sites]
            return self
        elif isinstance(keys,str):
            if keys in self.sites:
                return self.sites[keys]
            raise KeyError(f"Site '{keys}' not found")
        else:
            raise TypeError("Invalid key type")
    def __setitem__(self,keys,value):
        if isinstance(keys,(tuple,list)):
            if len(keys) == 2:
                site_name,specimen_name=keys
                self.sites[site_name].specimens[specimen_name]=value
            elif len(keys) == 1:
                site_name=keys[0]
                self.sites[site_name]=value
            else:
                for key in keys:
                    if key in self.sites:
                        self.sites[key]=value
        elif isinstance(keys,str):
            self.sites[keys]=value
        else:
            raise TypeError("Invalid key type")
    def __delitem__(self,keys):
        if isinstance(keys,(tuple,list)):
            if len(keys) == 2:
                site_name,specimen_name=keys
                if site_name in self.sites:
                    self.sites[site_name].__delitem__(specimen_name)
                    if not self.sites[site_name].specimens:
                        del self.sites[site_name]
                else:
                    raise KeyError(f"Site '{site_name}' not found")
            elif len(keys) == 1:
                site_name=keys[0]
                if site_name in self.sites:
                    del self.sites[site_name]
                else:
                    raise KeyError(f"Site '{site_name}' not found")
            else:
                for site_name in keys:
                    if site_name in self.sites:
                        del self.sites[site_name]
        elif isinstance(keys,str):
            if keys in self.sites:
                del self.sites[keys]
            else:
                raise KeyError(f"Site '{keys}' not found")
        else:
            raise TypeError("Invalid key type")


def _optional_stat(func,*args):
    try:
        with np.errstate(divide="raise",invalid="raise",over="raise"):
            result=func(*args)
        values=result.values() if isinstance(result,dict) else (result,)
        if all(np.isrealobj(v) and np.isfinite(v).all() for v in values):
            return result
    except (ArithmeticError,ValueError,TypeError,np.linalg.LinAlgError):
        return None
    return None


def _scat(x, y, threshold):
    if len(x) < 3:
        return None
    return _optional_stat(spdipr.calculate_scat, x, y, None, threshold)


def _corrected_arai_linearity(x, y):
    """CAL is Pearson r² for the paired RESET points, not the scalar NRM-loss fit."""
    return float(np.clip(np.corrcoef(x, y)[0, 1] ** 2, 0, 1))


def _update_arai_statistics(specimen, x, y, full_x, full_y):
    """Apply identical point thresholds to single rounds and paired RESET fits."""
    # Always replace unavailable values when narrowing a previously valid fit.
    specimen.f = specimen.g = specimen.q = specimen.g_lim = specimen.scat = None
    if len(x) >= 3:
        specimen.f = _optional_stat(spdipr.calculate_f, x, y)
        specimen.g = _optional_stat(spdipr.calculate_g, x, y)
        specimen.q = _optional_stat(spdipr.calculate_q, x, y)
        specimen.g_lim = spdipr.calculate_g_limit(len(x))
        specimen.scat = _scat(x, y, specimen.scat_beta)
    # k uses the full curve, while k' uses only the selected temperatures.
    specimen.k = _optional_stat(spdipr.calculate_k, full_x, full_y) if len(full_x) >= 4 else None
    specimen.k_prime = _optional_stat(spdipr.calculate_k_prime, x, y) if len(x) >= 4 else None


def _fit_arai(x,y):
    if len(x) != 2:
        return spdipr.perform_york_regression(x,y)
    fit=linregress(x,y)
    if fit.slope == 0:
        raise ValueError("A horizontal fit has no Arai X-intercept")
    with np.errstate(over="raise",divide="raise",invalid="raise"):
        x_int=-fit.intercept/fit.slope
    return dict(slope=fit.slope,sigma=None,beta=None,y_int=fit.intercept,x_int=x_int)


def _fit_line(fit,x):
    # For a rising fit, the intercepts do not span the measured data.
    if fit['slope'] > 0:
        bounds=np.array([np.min(x),np.max(x)])
        return np.column_stack((bounds,fit['slope']*bounds+fit['y_int']))
    return np.array([[0,fit['y_int']],[fit['x_int'],0]])


def _field_values(fit,lab_field):
    scale=float(lab_field)
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Expected a positive finite laboratory field")
    with np.errstate(over="raise",invalid="raise"):
        # Keep the signed estimate for display, export and user-defined filters.
        field=-fit['slope']*scale
        sigma=None if fit['sigma'] is None else fit['sigma']*scale
    if not np.isfinite(field) or (sigma is not None and not np.isfinite(sigma)):
        raise ValueError("Non-finite intensity or uncertainty")
    return field,sigma


def calculate_int(selectarray,lab_dc_field):
    points=np.asarray(selectarray)
    fit=_fit_arai(points[:,0],points[:,1])
    field,sigma=_field_values(fit,lab_dc_field)
    return fit['slope'],fit['sigma'],field,sigma,np.mean(points,axis=0)


class Resetspecimen:
    scat_beta = spdipr.DEFAULT_SCAT_BETA

    def set_scat_beta(self, threshold):
        """Refresh just SCAT, preserving the active ranges and fit caches."""
        if self.scat_beta == threshold:
            return
        self.scat_beta = threshold
        self.scat = _scat(self.select_reset_arai_x, self.select_reset_arai_y, threshold)
        for specimen in (self.specimen1, self.specimen2):
            specimen.scat_beta = threshold
            points = specimen.IZZIxydataintemprange
            specimen.scat = _scat(points[:, 0], points[:, 1], threshold)

    def range_scat(self, low, high, threshold):
        temps = self.unidata["Temperature"].to_numpy()
        mask = (temps >= low) & (temps <= high)
        return _scat(self.reset_arai_x.to_numpy()[mask], self.reset_arai_y.to_numpy()[mask], threshold)

    def __init__(self,specimen1,specimen2,alltemp=False,corArair=0.02,RESETlabB=None):
        self.specimen1=specimen1
        self.specimen2=specimen2
        self.corArair=corArair

        self._filter_cache={}
        self._filter_cache_key=None

        self.lab_B=specimen1.lab_B
        if RESETlabB is None:
            self.RESETlabB=specimen1.lab_B
        else:
            self.RESETlabB=RESETlabB
        self.specimen_name=specimen1.specimen_name
        self.R1NRM0=specimen1.NRM0
        self.R2TTRM=specimen2.NRM0
        self.R1ZIdata=pd.DataFrame([specimen1.alltemps,specimen1.ZI.PTRM,specimen1.ZI.NRM]).T
        self.R1ZIdata.columns =[ 'Temperature','pseudoR1PTRM','R1NRM']
        self.R2ZIdata=pd.DataFrame([specimen2.alltemps,specimen2.ZI.PTRM,specimen2.ZI.NRM]).T
        self.R2ZIdata.columns =[ 'Temperature','pseudoR2PTRM','R2NRM']
        self.ZIdata=pd.merge(self.R1ZIdata,self.R2ZIdata,on='Temperature',how='left')

        self.unidata=self.ZIdata.dropna(subset=['pseudoR2PTRM']).reset_index(drop=True)

        self.R2Mchange=self.unidata['R2NRM']
        self.reset_arai_x=self.unidata['pseudoR2PTRM']#*self.R1NRM0
        self.reset_arai_y=self.unidata['R1NRM']#*self.R2TTRM
        self.alltemps=specimen1.alltemps
        self.f=None
        self.fvds=None
        self.frac=None
        self.g=None
        self.g_lim=None
        self.gap_max=None
        self.q=None
        self.k=None
        self.k_prime=None
        self.scat=None
        self.vds=None
        self.partial_vds=None
        self.beta=None

        if 'NRM_x' in specimen1.IZZI.columns and 'NRM_y' in specimen1.IZZI.columns and 'NRM_z' in specimen1.IZZI.columns:
            self.zdata_all=np.array([
                specimen1.IZZI.NRM_x/self.R1NRM0,
                specimen1.IZZI.NRM_y/self.R1NRM0,
                specimen1.IZZI.NRM_z/self.R1NRM0
            ],dtype=float).T
            self.zdata_all_temps=np.array(specimen1.IZZI.temp_step,dtype=float)
        else:
            self.zdata_all=None
            self.zdata_all_temps=None
        self.zdata=None
        try:
            self.R1ptrmcheck=specimen1.Pcheck.reset_index(drop=True).loc[:,['temp_step','PTRM','NRM']].astype(float)
            self.R1ptrmcheck.loc[:,'temp_step']=self.R1ptrmcheck.loc[:,'temp_step']
            self.R1ptrm_baseline=specimen1.ptrm_baseline.reset_index(drop=True).loc[:,['temp_step','PTRM','NRM']].astype(float)
            self.R1ptrm_baseline.loc[:,'temp_step']=self.R1ptrm_baseline.loc[:,'temp_step']

        except:
            pass
        try:
            self.R2ptrmcheck=specimen2.Pcheck.reset_index(drop=True).loc[:,['temp_step','PTRM','NRM']].astype(float)
            self.R2ptrmcheck.loc[:,'temp_step']=self.R2ptrmcheck.loc[:,'temp_step']

            self.R2ptrm_baseline=specimen2.ptrm_baseline.reset_index(drop=True).loc[:,['temp_step','PTRM','NRM']].astype(float)
            self.R2ptrm_baseline.loc[:,'temp_step']=self.R2ptrm_baseline.loc[:,'temp_step']

        except:
            pass
        if alltemp:
            self.upperTemp=self.ZIdata['Temperature'].max()
            self.lowerTemp=self.ZIdata['Temperature'].min()

        else:
            self.upperTemp=specimen1.upperTemp
            self.lowerTemp=specimen1.lowerTemp
        self.ZItempbool=(self.ZIdata['Temperature']>=self.lowerTemp) & (self.ZIdata['Temperature']<=self.upperTemp)
        self.Pchecktempbool=(np.array(self.R1ptrmcheck.temp_step)>=self.lowerTemp)&(np.array(self.R1ptrmcheck.temp_step)<=self.upperTemp)
        self.unitempbool=(self.unidata['Temperature']>=self.lowerTemp) & (self.unidata['Temperature']<=self.upperTemp)

        self.select_reset_arai_x=np.array(self.unidata.loc[self.unitempbool,'pseudoR2PTRM'],dtype=float)
        self.select_reset_arai_y=np.array(self.unidata.loc[self.unitempbool,'R1NRM'],dtype=float)
        self.select_R2Mchange=np.array(self.unidata.loc[self.unitempbool,'R2NRM'],dtype=float)


        if self.zdata_all is not None and self.zdata_all_temps is not None:
            zdata_tempbool=(self.zdata_all_temps >= self.lowerTemp) & (self.zdata_all_temps <= self.upperTemp)
            self.zdata=self.zdata_all[zdata_tempbool]

            indices=np.where(zdata_tempbool)[0]
            if len(indices) > 0:
                self.zdata_start_index=indices[0]
                self.zdata_end_index=indices[-1]
            else:
                self.zdata_start_index=0
                self.zdata_end_index=0
        else:
            self.zdata=None
            self.zdata_start_index=0
            self.zdata_end_index=0

        self.selectZIdata=self.ZIdata.loc[self.ZItempbool,:].reset_index(drop=True)
        self.R1selectcheck=self.R1ptrmcheck.loc[self.Pchecktempbool,:].reset_index(drop=True)
        self.R2selectcheck=self.R2ptrmcheck.loc[self.Pchecktempbool,:].reset_index(drop=True)
        self.uniselectdata=self.unidata.loc[self.unitempbool,:].reset_index(drop=True)
        self.n=len(self.uniselectdata)
        self.Maxptrm=np.max([self.ZIdata['pseudoR1PTRM'].max(),self.ZIdata['pseudoR2PTRM'].max()])
        self.Maxnrm=np.max([self.ZIdata['R1NRM'].max(),self.ZIdata['R2NRM'].max()])
        self.Maxrange=np.max([self.Maxptrm,self.Maxnrm])
        self.uniptrmall=np.array([self.unidata['pseudoR1PTRM'],self.unidata['pseudoR2PTRM']],dtype=float).T

        self.uniptrmselect=np.array([self.uniselectdata['pseudoR1PTRM'],self.uniselectdata['pseudoR2PTRM']],dtype=float).T
        self.uninrmselect=np.array([-self.uniselectdata['R2NRM']+self.R2TTRM,self.uniselectdata['R1NRM']],dtype=float).T
        self._update_specimen_derived_values()
        self._calculate_regression()
        self._calculate_spd_parameters()

        try:
            self.Reset_anisf=self.anisoz/self.anisox
        except:
            self.Reset_anisf=1

        self._calculate_B_reset()

    def _calculate_spd_parameters(self):
        x, y = self.select_reset_arai_x, self.select_reset_arai_y
        _update_arai_statistics(self, x, y, self.reset_arai_x, self.reset_arai_y)
        self.fvds = None
        self.vds=self.partial_vds=self.frac=self.gap_max=None

        if self.zdata_all is not None and len(self.zdata_all) >= 3 and self.zdata_end_index > self.zdata_start_index:
            args=(self.zdata_all,self.zdata_start_index,self.zdata_end_index)
            vds=_optional_stat(spdipr.compute_vds,*args)
            if vds is not None:
                self.vds=vds['vds']
                self.partial_vds=vds['partial_vds']
                self.frac=vds['FRAC']
                self.gap_max=vds['GAP_MAX']
            if len(x) >= 3 and self.R1NRM0:
                self.fvds=_optional_stat(spdipr.calculate_fvds,
                    x/self.R1NRM0,y/self.R1NRM0,*args)

    def _calculate_B_reset(self):
        self.kline=self.kbanc=self.beta=self.cal=self.B_reset=None
        self.B_resetsigma=self.B_resetup=self.B_resetdown=None
        self._calculate_addk()
        try:
            fit=_fit_arai(self.select_reset_arai_x,self.select_reset_arai_y)
            with np.errstate(over="raise",invalid="raise"):
                field,sigma=_field_values(fit,self.RESETlabB*self.Reset_anisf)
                if sigma is not None:
                    upper,lower=field+2*sigma,field-2*sigma
                    if not np.isfinite([upper,lower]).all():
                        return
                    self.B_resetup,self.B_resetdown=upper,lower
            self.beta=fit['beta']
            self.kline=_fit_line(fit,self.select_reset_arai_x)
            self.kbanc=fit['slope']
            self.B_reset,self.B_resetsigma=field,sigma
            if len(self.select_reset_arai_x) >= 3:
                self.cal = _optional_stat(_corrected_arai_linearity,
                                          self.select_reset_arai_x, self.select_reset_arai_y)
        except (ValueError,ArithmeticError,TypeError):
            # A failed Arai fit cannot be replaced by the separate NRM fit.
            return

    def _calculate_addk(self):

        try:
            last_x=float(self.reset_arai_x.iloc[-1]) if hasattr(self.reset_arai_x,'iloc') else float(self.reset_arai_x[-1])
            last_y=float(self.reset_arai_y.iloc[-1]) if hasattr(self.reset_arai_y,'iloc') else float(self.reset_arai_y[-1])
            r2_first=float(self.R2Mchange.iloc[0]) if hasattr(self.R2Mchange,'iloc') else float(self.R2Mchange[0])

            if last_x != r2_first:
                slope=last_y/(last_x-r2_first)
                self.addk=slope if np.isfinite([last_x,last_y,r2_first,slope]).all() else None
            else:
                self.addk=None
        except Exception:
            self.addk=None

    def REchange_temp(self,lowerTemp,upperTemp):
        """Apply a range to both runs and the RESET fit as one operation."""
        lowerTemp,upperTemp=float(lowerTemp),float(upperTemp)
        if not np.isfinite([lowerTemp,upperTemp]).all() or lowerTemp >= upperTemp:
            raise ValueError("Temperature bounds must be finite and increasing")

        # Filtering and fitting replace derived attributes and cache dictionaries.
        # Keep the original references, including cached arrays and raw data.
        previous=[(obj,vars(obj).copy()) for obj in (self,self.specimen1,self.specimen2)]
        try:
            self._apply_temperature_range(lowerTemp,upperTemp)
            if self.B_reset is None or not np.isfinite(self.B_reset):
                raise ValueError("No valid RESET fit for the selected temperature range")
        except Exception:
            for obj,state in previous:
                vars(obj).clear()
                vars(obj).update(state)
            raise

    def _apply_temperature_range(self,lowerTemp,upperTemp):

        cache_key=(lowerTemp,upperTemp)
        if self._filter_cache_key == cache_key and self._filter_cache:
            self._restore_from_cache()
        else:
            self._perform_filtering(lowerTemp,upperTemp)
            self._cache_filter_results(cache_key)

        if self.n < 2:
            raise ValueError("Select at least two temperature steps")

        self.specimen1.change_temp(self.specimen1.specimeninfor,lowerTemp=lowerTemp,upperTemp=upperTemp)
        self.specimen2.change_temp(self.specimen2.specimeninfor,lowerTemp=lowerTemp,upperTemp=upperTemp)

        self._update_specimen_derived_values()

        self._calculate_regression()
        self._calculate_spd_parameters()

        self._calculate_B_reset()


    def _perform_filtering(self,lowerTemp,upperTemp):

        self.lowerTemp=lowerTemp
        self.upperTemp=upperTemp

        zi_temps=np.asarray(self.ZIdata['Temperature'].values)
        pcheck_temps=np.asarray(self.R1ptrmcheck.temp_step.values)
        uni_temps=np.asarray(self.unidata['Temperature'].values)

        self.ZItempbool=(zi_temps >= lowerTemp) & (zi_temps <= upperTemp)
        self.Pchecktempbool=(pcheck_temps >= lowerTemp) & (pcheck_temps <= upperTemp)
        self.unitempbool=(uni_temps >= lowerTemp) & (uni_temps <= upperTemp)

        self.select_reset_arai_x=np.asarray(self.unidata.loc[self.unitempbool,'pseudoR2PTRM'].values,dtype=float)
        self.select_reset_arai_y=np.asarray(self.unidata.loc[self.unitempbool,'R1NRM'].values,dtype=float)
        self.select_R2Mchange=np.asarray(self.unidata.loc[self.unitempbool,'R2NRM'].values,dtype=float)

        if self.zdata_all is not None and self.zdata_all_temps is not None:
            zdata_tempbool=(self.zdata_all_temps >= lowerTemp) & (self.zdata_all_temps <= upperTemp)
            self.zdata=self.zdata_all[zdata_tempbool]
            indices=np.where(zdata_tempbool)[0]
            if len(indices) > 0:
                self.zdata_start_index=indices[0]
                self.zdata_end_index=indices[-1]
            else:
                self.zdata_start_index=0
                self.zdata_end_index=0
        else:
            self.zdata=None
            self.zdata_start_index=0
            self.zdata_end_index=0

        self.selectZIdata=self.ZIdata.loc[self.ZItempbool,:].reset_index(drop=True)
        self.R1selectcheck=self.R1ptrmcheck.loc[self.Pchecktempbool,:].reset_index(drop=True)
        self.R2selectcheck=self.R2ptrmcheck.loc[self.Pchecktempbool,:].reset_index(drop=True)
        self.uniselectdata=self.unidata.loc[self.unitempbool,:].reset_index(drop=True)
        self.n=len(self.uniselectdata)

        self.uniptrmselect=np.array([self.uniselectdata['pseudoR1PTRM'].values,
                                       self.uniselectdata['pseudoR2PTRM'].values],dtype=float).T
        self.uninrmselect=np.array([-self.uniselectdata['R2NRM'].values + self.R2TTRM,
                                      self.uniselectdata['R1NRM'].values],dtype=float).T

    def _cache_filter_results(self,cache_key):

        self._filter_cache_key=cache_key
        self._filter_cache={
            'lowerTemp': self.lowerTemp,
            'upperTemp': self.upperTemp,
            'ZItempbool': self.ZItempbool.copy() if isinstance(self.ZItempbool,np.ndarray) else self.ZItempbool,
            'Pchecktempbool': self.Pchecktempbool.copy() if isinstance(self.Pchecktempbool,np.ndarray) else self.Pchecktempbool,
            'unitempbool': self.unitempbool.copy() if isinstance(self.unitempbool,np.ndarray) else self.unitempbool,
            'select_reset_arai_x': self.select_reset_arai_x.copy(),
            'select_reset_arai_y': self.select_reset_arai_y.copy(),
            'select_R2Mchange': self.select_R2Mchange.copy(),
            'zdata': self.zdata.copy() if self.zdata is not None else None,
            'zdata_start_index': self.zdata_start_index,
            'zdata_end_index': self.zdata_end_index,
            'selectZIdata': self.selectZIdata.copy(),
            'R1selectcheck': self.R1selectcheck.copy(),
            'R2selectcheck': self.R2selectcheck.copy(),
            'uniselectdata': self.uniselectdata.copy(),
            'n': self.n,
            'uniptrmselect': self.uniptrmselect.copy(),
            'uninrmselect': self.uninrmselect.copy(),
        }

    def _restore_from_cache(self):

        cache=self._filter_cache
        self.lowerTemp=cache['lowerTemp']
        self.upperTemp=cache['upperTemp']
        self.ZItempbool=cache['ZItempbool']
        self.Pchecktempbool=cache['Pchecktempbool']
        self.unitempbool=cache['unitempbool']
        self.select_reset_arai_x=cache['select_reset_arai_x']
        self.select_reset_arai_y=cache['select_reset_arai_y']
        self.select_R2Mchange=cache['select_R2Mchange']
        self.zdata=cache['zdata']
        self.zdata_start_index=cache['zdata_start_index']
        self.zdata_end_index=cache['zdata_end_index']
        self.selectZIdata=cache['selectZIdata']
        self.R1selectcheck=cache['R1selectcheck']
        self.R2selectcheck=cache['R2selectcheck']
        self.uniselectdata=cache['uniselectdata']
        self.n=cache['n']
        self.uniptrmselect=cache['uniptrmselect']
        self.uninrmselect=cache['uninrmselect']

    def _update_specimen_derived_values(self):

        self.R1mad_anc=self.specimen1.mad_anc
        self.R1mad_free=self.specimen1.mad_free
        self.R1dang=self.specimen1.dang
        self.R2mad_anc=self.specimen2.mad_anc
        self.R2mad_free=self.specimen2.mad_free
        self.R2dang=self.specimen2.dang

        def slope_interval(specimen):
            slope,sigma=specimen.kbanc,specimen.kbanc_sigma
            if slope is None or sigma is None:
                return [None,None if slope is None else abs(slope),None],None,None
            values=[abs(slope+2*sigma),abs(slope),abs(slope-2*sigma)]
            return values,min(values),max(values)

        self.R1k,self.R1k_min,self.R1k_max=slope_interval(self.specimen1)
        self.R2k,self.R2k_min,self.R2k_max=slope_interval(self.specimen2)
        self.R1ksigma=self.specimen1.kbanc_sigma
        self.R2ksigma=self.specimen2.kbanc_sigma
        self.DRktest=None
        if self.R1k_min is not None and self.R2k_min is not None:
            self.DRktest=not (self.R1k_min > self.R2k_max or self.R2k_min > self.R1k_max)

        self.R1PCAline=self.specimen1.PCAline
        self.R2PCAline=self.specimen2.PCAline

    def _calculate_regression(self):
        self.NRMline=self.NRMK=self.NRMR=self.NRMKerror=None
        self.valid_NRMR=False
        x,y=self.uninrmselect.T
        try:
            fit=_fit_arai(x,y)
            with np.errstate(over="raise",invalid="raise",divide="raise"):
                r_squared=np.corrcoef(x,y)[0,1]**2
            if not np.isfinite(r_squared):
                return
        except (ValueError,ArithmeticError,TypeError):
            return
        self.NRMline=_fit_line(fit,x)
        self.NRMK=fit['slope']
        self.NRMR=r_squared
        self.NRMKerror=fit['sigma']
        self.valid_NRMR=len(x) >= 3 and abs(r_squared-1) <= self.corArair

    def invalidate_filter_cache(self):

        self._filter_cache={}
        self._filter_cache_key=None


class Resetsite():
    specimen_type = Resetspecimen

    def __init__(self,site1,site2):
        self.specimens={}
        self.site_name=site1.site_name
        self.site1=site1
        self.site2=site2

    def add_specimen(self,specimen1,specimen2,alltemp=False,rTRMkcr=0.02,rTRMrcr=0.02,corArair=0.02,RESETlabB=None):

        self.specimens[specimen1.specimen_name]=self.specimen_type(specimen1,specimen2,alltemp=alltemp,
                                                                corArair=corArair,
                                                                RESETlabB=RESETlabB)

    def __getitem__(self,keys):
        if isinstance(keys,(tuple,list)):
            if len(keys) == 1:
                specimen_name=keys[0]
                return self.specimens[specimen_name]
            else:
                new_site=Site(self.name,self.data)
                for key in keys:
                    if key in self.specimens:
                        new_site.specimens[key]=self.specimens[key]
                return new_site
        elif isinstance(keys,str):
            return self.specimens[keys]
        else:
            raise TypeError("Invalid key type")

    def __setitem__(self,keys,value):
        if isinstance(keys,(tuple,list)):
            if len(keys) == 1:
                specimen_name=keys[0]
                self.specimens[specimen_name]=value
            else:
                for key in keys:
                    if key in self.specimens:
                        self.specimens[key]=value
        elif isinstance(keys,str):
            self.specimens[keys]=value
        else:
            raise TypeError("Invalid key type")
    def __delitem__(self,keys):
        if isinstance(keys,(tuple,list)):
            if len(keys) == 1:
                specimen_name=keys[0]
                if specimen_name in self.specimens:
                    del self.specimens[specimen_name]
                else:
                    raise KeyError(f"Specimen '{specimen_name}' not found")
            else:
                for key in keys:
                    if key in self.specimens:
                        del self.specimens[key]
        elif isinstance(keys,str):
            if keys in self.specimens:
                del self.specimens[keys]
            else:
                raise KeyError(f"Specimen '{keys}' not found")
        else:
            raise TypeError("Invalid key type")
    def siteslist(self):
        return [self.site_name]
    def specimenslist(self):
        return list(self.specimens.keys())

class resetdata:
    site_type = Resetsite
    round_type = mqpintdata

    @classmethod
    def from_files(cls, r1_file, r2_file, labf_file=None, *, progress=None):
        """Read and fit both rounds. Optional progress(percent, message) runs inline."""
        def report(percent, message):
            if progress is not None:
                progress(percent, message)

        report(10, "Reading data files...")
        a, info_a, log_a, b, info_b, log_b = drc.irresettype_convert(
            R1_file=r1_file, R2_file=r2_file, labf_file=labf_file,
        )
        report(70, "Validating data...")
        if a.empty or b.empty:
            errors = ["Failed to load data from files."]
            logs = []
            for number, frame, log in ((1, a, log_a), (2, b, log_b)):
                if frame.empty:
                    errors.append(f"Round {number} produced no valid data.")
                if log:
                    logs.append(f"Round {number} log:")
                    logs.extend(str(item) for item in log if item)
            if logs:
                errors.extend(["", "Details:", *logs[-12:]])
            raise ValueError("\n".join(errors))

        report(80, "Processing Round 1 data...")
        first = cls.round_type.from_measurements(a, info_a)
        report(90, "Processing Round 2 data...")
        second = cls.round_type.from_measurements(b, info_b)
        report(95, "Fitting RESET specimens...")
        return cls.from_rounds(first, second)

    @classmethod
    def from_rounds(cls, R1, R2, redofile=None, alltemp=False, corArair=0.02, RESETlabB=None):
        if redofile is not None:
            R1.change_temp(redofile=redofile)
            R2.change_temp(redofile=redofile)
        return cls(R1, R2, alltemp=alltemp, corArair=corArair, RESETlabB=RESETlabB)

    def __init__(self,R1=None,R2=None,alltemp=False,corArair=0.02,RESETlabB=None):
        self._is_selection=False
        self._selected_sites=None
        self.site={}
        if R1 is None or R2 is None:
            pass
        else:
            siteslist=R2.siteslist()
            for site_name in siteslist:
                self.site1=R1[site_name]
                self.site2=R2[site_name]
                self.site[site_name]=self.site_type(self.site1,self.site2)
                specimenlist=self.site2.specimenslist()
                for specimen in specimenlist:
                    specimen1=self.site1[specimen]
                    specimen2=self.site2[specimen]
                    self.site[site_name].add_specimen(specimen1,specimen2,alltemp=alltemp,
                                                        )


    def siteslist(self):
        return list(self.site.keys())

    def __getitem__(self,keys):
        if self._is_selection and self._selected_sites:
            specimen_keys=keys
            result=type(self)()
            for site_name in self._selected_sites:
                if site_name in self.site:
                    result.site[site_name]=self.site[site_name]
            if isinstance(specimen_keys,(tuple,list)) and len(specimen_keys) > 0:
                for site_name in list(result.site.keys()):
                    site_obj=result.site[site_name]
                    all_specimens=site_obj.specimenslist()
                    to_remove=[spec for spec in all_specimens if spec not in specimen_keys]
                    for spec_name in to_remove:
                        del site_obj.specimens[spec_name]
                    if not site_obj.specimens:
                        del result.site[site_name]

            elif isinstance(specimen_keys,str):
                for site_name in list(result.site.keys()):
                    site_obj=result.site[site_name]
                    all_specimens=site_obj.specimenslist()
                    to_remove=[spec for spec in all_specimens if spec != specimen_keys]
                    for spec_name in to_remove:
                        del site_obj.specimens[spec_name]
                    if not site_obj.specimens:
                        del result.site[site_name]

            self._is_selection=False
            self._selected_sites=None
            return result
        if isinstance(keys,(tuple,list)):
            self._is_selection=True
            self._selected_sites=[k for k in keys if k in self.site]
            return self
        elif isinstance(keys,str):
            if keys in self.site:
                return self.site[keys]
            raise KeyError(f"Site '{keys}' not found")
        else:
            raise TypeError("Invalid key type")
    def __setitem__(self,keys,value):
        if isinstance(keys,(tuple,list)):
            if len(keys) == 2:
                site_name,specimen_name=keys
                self.site[site_name].specimens[specimen_name]=value
            elif len(keys) == 1:
                site_name=keys[0]
                self.site[site_name]=value
            else:
                for key in keys:
                    if key in self.site:
                        self.site[key]=value
        elif isinstance(keys,str):
            self.site[keys]=value
        else:
            raise TypeError("Invalid key type")
    def __delitem__(self,keys):
        if isinstance(keys,(tuple,list)):
            if len(keys) == 2:
                site_name,specimen_name=keys
                if site_name in self.site:
                    self.site[site_name].__delitem__(specimen_name)
                    if not self.site[site_name].specimens:
                        del self.site[site_name]
                else:
                    raise KeyError(f"Site '{site_name}' not found")
            elif len(keys) == 1:
                site_name=keys[0]
                if site_name in self.site:
                    del self.site[site_name]
                else:
                    raise KeyError(f"Site '{site_name}' not found")
            else:
                for site_name in keys:
                    if site_name in self.site:
                        del self.site[site_name]
        elif isinstance(keys,str):
            if keys in self.site:
                del self.site[keys]
            else:
                raise KeyError(f"Site '{keys}' not found")
        else:
            raise TypeError("Invalid key type")


# Historical public entry points, also used by the plotting subclasses.
load_reset = resetdata.from_files
makemqPint = mqpintdata.from_measurements
makereset = resetdata.from_rounds
