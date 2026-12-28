
import os
import pandas as pd
import numpy as np

import shutil

"""
Supported file formats:Excel (.xlsx,.xls),CSV (.csv),TXT (.txt - tab-delimited)
"""

DM=[]
CRIT_MAP=[]
VOCAB={}


def normalize_dataframe_columns(df):
    if df is None or df.empty:
        return df

    df=df.copy()
    normalized_columns=[]
    for col in df.columns:
        if isinstance(col,str):
            cleaned=col.replace('\ufeff','').strip()
        else:
            cleaned=col
        normalized_columns.append(cleaned)
    df.columns=normalized_columns
    return df


def summarize_input_dataframe(df,filepath):
    required_columns=['specimen','treatment','treatment_type','moment','dec_s','inc_s']
    actual_columns=[str(col) for col in df.columns]
    missing_columns=[col for col in required_columns if col not in df.columns]
    return {
        'file':os.path.basename(filepath),
        'rows':len(df.index),
        'columns':actual_columns,
        'missing':missing_columns,
    }


def read_table_file(filepath):
    ext=os.path.splitext(filepath)[1].lower()

    if ext in ['.xlsx','.xls']:
        return normalize_dataframe_columns(pd.read_excel(filepath))

    if ext == '.csv':
        csv_attempts=[
            {'encoding':'utf-8'},
            {'encoding':'utf-8-sig'},
            {'encoding':'gbk'},
            {'encoding':'latin-1'},
            {'sep':None,'engine':'python','encoding':'utf-8'},
            {'sep':None,'engine':'python','encoding':'utf-8-sig'},
            {'sep':None,'engine':'python','encoding':'gbk'},
        ]
        last_error=None
        for kwargs in csv_attempts:
            try:
                return normalize_dataframe_columns(pd.read_csv(filepath,**kwargs))
            except Exception as e:
                last_error=e
        raise last_error

    if ext in ['.txt','.dat','']:
        text_attempts=[
            {'sep':'\t','encoding':'utf-8'},
            {'sep':'\t','encoding':'utf-8-sig'},
            {'sep':',','encoding':'utf-8'},
            {'sep':',','encoding':'utf-8-sig'},
            {'sep':'\t','encoding':'gbk'},
            {'sep':',','encoding':'gbk'},
            {'delim_whitespace':True,'encoding':'utf-8'},
            {'delim_whitespace':True,'encoding':'gbk'},
            {'sep':None,'engine':'python','encoding':'utf-8'},
            {'sep':None,'engine':'python','encoding':'gbk'},
        ]
        last_error=None
        for kwargs in text_attempts:
            try:
                return normalize_dataframe_columns(pd.read_csv(filepath,**kwargs))
            except Exception as e:
                last_error=e
        raise last_error

    raise ValueError(f"Unsupported file format:{ext}")

def cart2dir(cart):

    cart=np.array(cart)
    rad=np.pi/180.  
    if len(cart.shape) > 1:
        Xs,Ys,Zs=cart[:,0],cart[:,1],cart[:,2]
    else: 
        Xs,Ys,Zs=cart[0],cart[1],cart[2]
    if np.iscomplexobj(Xs):
        Xs=Xs.real
    if np.iscomplexobj(Ys):
        Ys=Ys.real
    if np.iscomplexobj(Zs):
        Zs=Zs.real
    Rs=np.sqrt(Xs**2+Ys**2+Zs**2)  
    Decs=(np.arctan2(Ys,Xs) / rad) % 360.
    try:

        Incs=np.arcsin(Zs / Rs) / rad
    except:
        print('trouble in cart2dir')  
        return np.zeros(3)
    direction_array=np.array([Decs,Incs,Rs]).transpose()  
    return direction_array  

def dir2cart(d):

    rad=np.pi/180.
    ints=np.ones(len(d)).transpose()  
    d=np.array(d).astype('float')
    if len(d.shape) > 1: 
        decs,incs=d[:,0]*rad,d[:,1]*rad
        if d.shape[1]==3:
            ints=d[:,2]  
    else:
        decs,incs=np.array(float(d[0]))*rad,np.array(float(d[1]))*rad
        if len(d)==3:
            ints=np.array(d[2])
        else:
            ints=np.array([1.])
    cart=np.array([ints*np.cos(decs)*np.cos(incs),ints *
                     np.sin(decs)*np.cos(incs),ints*np.sin(incs)])
    cart=np.array([ints*np.cos(decs)*np.cos(incs),ints *
                     np.sin(decs)*np.cos(incs),ints*np.sin(incs)]).transpose()
    return cart


def fix_directories(input_dir_path,dir_path):
    if not input_dir_path:
        input_dir_path="."
    if not dir_path:
        dir_path="."
    return input_dir_path,dir_path

def resolve_file_name(filename,dir_path):
    if not filename:
        return ""
    if os.path.isabs(filename):
        return filename
    return os.path.join(dir_path,filename)

def parse_site(sample,samp_con,Z=1):
    Z=int(Z) if Z else 1
    samp_con=str(samp_con)
    
    if samp_con=="1":
        return sample
    elif samp_con=="2":
        return sample[:-1]
    elif samp_con=="3":
        parts=sample.split('-')
        if len(parts) >= 2:
            return parts[0]
        return sample
    elif samp_con=="4":
        return sample[:-Z] if len(sample) > Z else sample
    elif samp_con=="5":
        return sample
    elif samp_con=="7":
        return sample[:Z] if len(sample) >= Z else sample
    else:
        return sample



def angle(D1,D2):

    D1=np.array(D1)
    if len(D1.shape) > 1:
        D1=D1[:,0:2] 
    else:
        D1=D1[:2]
    D2=np.array(D2)
    if len(D2.shape) > 1:
        D2=D2[:,0:2]  
    else:
        D2=D2[:2]
    X1=dir2cart(D1) 
    X2=dir2cart(D2)
    angles=[] 
    for k in range(X1.shape[0]):
        angle=np.arccos(np.dot(X1[k],X2[k]))*\
            180. / np.pi 
        angle=angle % 360.
        angles.append(angle)
    return np.array(angles)

def get_azpl(cdec,cinc,gdec,ginc):
    azimuth=cdec - gdec
    plunge=cinc - ginc
    return azimuth,plunge

def orient(azimuth,plunge,or_con):
    if or_con=="1":
        return azimuth,plunge
    elif or_con=="2":
        return azimuth+90,-plunge
    elif or_con=="3":
        return azimuth,plunge
    else:
        return azimuth,plunge

def measurements_methods3(MeasRecs,noave=False):
    """Process measurement records"""
    if not MeasRecs:
        return []
    return MeasRecs

def magic_write(filename,data,table_type,dataframe=False):
    if dataframe:
        if hasattr(data,'empty') and data.empty:
            return
    else:
        if not data:
            return
    
    if dataframe and hasattr(data,'to_csv'):
        with open(filename,'w') as f:
            f.write(f"tab\t{table_type}\n")
        data.to_csv(filename,sep='\t',index=False,mode='a')
    else:
        if not data:
            return
        all_keys=set()
        for record in data:
            all_keys.update(record.keys())
        all_keys=sorted(list(all_keys))
        
        with open(filename,'w') as f:
            f.write(f"tab\t{table_type}\n")
            f.write('\t'.join(all_keys)+'\n')
            
            for record in data:
                row=[]
                for key in all_keys:
                    value=record.get(key,'')
                    if value is None:
                        value=''
                    row.append(str(value))
                f.write('\t'.join(row)+'\n')

def fillkeys(records):
    """Fill missing keys in records"""
    if not records:
        return records,[]
    all_keys=set()
    for record in records:
        all_keys.update(record.keys())
    all_keys=sorted(list(all_keys))
    filled_records=[]
    for record in records:
        filled_record={}
        for key in all_keys:
            filled_record[key]=record.get(key,'')
        filled_records.append(filled_record)
    
    return filled_records,all_keys

def get_unique_treatment_types(measurements_df):
    """Get unique treatment types from measurements DataFrame"""
    if measurements_df.empty:
        return []
    
    treatment_types=set()
    if 'method_codes' in measurements_df.columns:
        for method_codes in measurements_df['method_codes'].dropna():
            codes=str(method_codes).split(':')
            for code in codes:
                if code.startswith('LT-'):
                    treatment_types.add(code)
    
    return sorted(list(treatment_types))

def extract_treatment_step(method_codes):
    """Extract treatment step from method codes"""
    if pd.isna(method_codes) or not method_codes:
        return 0
    
    codes=str(method_codes).split(':')
    for code in codes:
        if code.startswith('LT-'):
            parts=code.split('-')
            if len(parts) > 1:
                try:
                    return float(parts[-1])
                except ValueError:
                    continue
    return 0

def get_treatment_value(row):
    """Get treatment value from row based on treatment type"""
    treatment_ac=row.get('treat_ac_field','')
    treatment_dc=row.get('treat_dc_field','')
    treatment_temp=row.get('treat_temp','')
    if treatment_temp and str(treatment_temp) not in ['','0','nan']:
        try:
            return float(treatment_temp)
        except (ValueError,TypeError):
            pass
    
    if treatment_dc and str(treatment_dc) not in ['','0','nan']:
        try:
            return float(treatment_dc)*1000  # Convert to mT
        except (ValueError,TypeError):
            pass
    
    if treatment_ac and str(treatment_ac) not in ['','0','nan']:
        try:
            return float(treatment_ac)*1000  # Convert to mT
        except (ValueError,TypeError):
            pass
    
    return 0

def calculate_magnetic_moment(row):
    """Calculate magnetic moment from magnetization components"""
    try:
        magn_x=float(row.get('magn_x',0)) if row.get('magn_x') not in ['',None] else 0
        magn_y=float(row.get('magn_y',0)) if row.get('magn_y') not in ['',None] else 0
        magn_z=float(row.get('magn_z',0)) if row.get('magn_z') not in ['',None] else 0
        
        moment=np.sqrt(magn_x**2+magn_y**2+magn_z**2)
        return moment
    except (ValueError,TypeError):
        return 0

def calculate_directions(row):
    """Calculate declination and inclination from magnetization components"""
    try:
        magn_x=float(row.get('magn_x',0)) if row.get('magn_x') not in ['',None] else 0
        magn_y=float(row.get('magn_y',0)) if row.get('magn_y') not in ['',None] else 0
        magn_z=float(row.get('magn_z',0)) if row.get('magn_z') not in ['',None] else 0
        if magn_x==0 and magn_y==0 and magn_z==0:
            return 0,0
        dec=np.degrees(np.arctan2(magn_y,magn_x))
        if dec < 0:
            dec += 360

        r=np.sqrt(magn_x**2+magn_y**2+magn_z**2)
        inc=np.degrees(np.arcsin(magn_z / r))
        
        return dec,inc
    except (ValueError,TypeError,ZeroDivisionError):
        return 0,0

def get_treatment_type(method_codes):
    """Get treatment type from method codes"""
    if pd.isna(method_codes) or not method_codes:
        return 'Unknown'
    
    codes=str(method_codes).split(':')
    for code in codes:
        if code.startswith('LT-'):
            if 'AF' in code or 'AF-' in code:
                return 'AF'
            elif 'T' in code or 'TEMP' in code or 'TH' in code:
                return 'Thermal'
            elif 'IRM' in code:
                return 'IRM'
            elif 'ARM' in code:
                return 'ARM'
            elif 'PTRM' in code:
                return 'pTRM'
            else:
                return 'Other'
    return 'Unknown'

def make_midle_df(measurements_df):
    if measurements_df.empty:
        print("Warning:measurements_df is empty")
        return pd.DataFrame()
    df=measurements_df.copy()

    df['treatment_step']=0
    df['treatment_value']=0
    df['magnetic_moment']=0
    df['declination']=0
    df['inclination']=0
    df['treatment_type']='Unknown'

    for idx,row in df.iterrows():

        df.at[idx,'treatment_step']=extract_treatment_step(row.get('method_codes',''))
        df.at[idx,'treatment_value']=get_treatment_value(row)
        df.at[idx,'treatment_type']=get_treatment_type(row.get('method_codes',''))

        df.at[idx,'magnetic_moment']=calculate_magnetic_moment(row)
        dec,inc=calculate_directions(row)
        df.at[idx,'declination']=dec
        df.at[idx,'inclination']=inc

    if 'specimen' in df.columns:
        df=df.sort_values(['specimen','treatment_value']).reset_index(drop=True)

    middle_columns=[
        'specimen','sample','treatment_step','treatment_value',
        'treatment_type','magnetic_moment','declination','inclination',
        'magn_x','magn_y','magn_z','method_codes'
    ]

    available_columns=[col for col in middle_columns if col in df.columns]
    middle_df=df[available_columns].copy()
        
    return middle_df

def process_specimen_data(middle_df,specimen_name):
    if middle_df.empty or 'specimen' not in middle_df.columns:
        return pd.DataFrame()
    
    specimen_data=middle_df[middle_df['specimen']==specimen_name].copy()

    if 'treatment_value' in specimen_data.columns:
        specimen_data=specimen_data.sort_values('treatment_value').reset_index(drop=True)
    
    return specimen_data

def get_specimen_list(middle_df):

    if middle_df.empty or 'specimen' not in middle_df.columns:
        return []
    
    return sorted(middle_df['specimen'].unique().tolist())

def filter_by_treatment_type(middle_df,treatment_type):

    if middle_df.empty or 'treatment_type' not in middle_df.columns:
        return pd.DataFrame()
    
    filtered_df=middle_df[middle_df['treatment_type']==treatment_type].copy()
    return filtered_df


def generic(magfile="",dir_path=".",meas_file="measurements.txt",
            spec_file="specimens.txt",samp_file="samples.txt",site_file="sites.txt",
            loc_file="locations.txt",user="",labfield=0,labfield_phi=0,labfield_theta=0,
            experiment="",cooling_times_list=[],sample_nc=[1,0],site_nc=[1,0],
            location="unknown",lat="",lon="",noave=False,input_dir_path="",
            return_middle_df=False):

    def sort_magic_file(path,ignore_lines_n,sort_by_this_name):
        """Sort magic file"""
        DATA={}
        fin=open(path,'r')
        header=[]
        
        for i in range(ignore_lines_n):
            fin.readline()
        header=fin.readline().strip('\n').split('\t')
        
        for line in fin.readlines():
            if line[0]=="#":
                continue
            tmp_data={}
            tmp_line=line.strip('\n').split('\t')
            for i in range(len(tmp_line)):
                if i >= len(header):
                    continue
                tmp_data[header[i]]=tmp_line[i]
            DATA[tmp_data[sort_by_this_name]]=tmp_data
        fin.close()
        return DATA

    def read_generic_file(path,average_replicates):
        """
        Read generic file - supports Excel (.xlsx,.xls),CSV (.csv),and TXT (.txt) formats
        Automatically detects format based on file extension
        """
        DATA={}

        try:
            df=read_table_file(path)

            # Convert DataFrame to dictionary format expected by the rest of the code
            for _,row in df.iterrows():
                tmp_data=row.to_dict()
                tmp_data={k:str(v) if not pd.isna(v) else '' for k,v in tmp_data.items()}
                specimen_name=tmp_data.get('specimen','')
                if specimen_name:
                    if specimen_name not in DATA:
                        DATA[specimen_name]=[]
                    DATA[specimen_name].append(tmp_data)
            return DATA
            
        except Exception as e:
            print(f"-E- Error reading file {path}:{str(e)}")
            return {}

    def get_upper_level_name(name,nc):
        """Get upper level name based on naming convention"""
        nc_num,nc_char=nc[0],nc[1] if len(nc) > 1 else 0
        
        if nc_num==1:
            return name
        elif nc_num==2:
            return name[:-1] if len(name) > 1 else name
        elif nc_num==3:
            parts=name.split('-')
            return parts[0] if parts else name
        elif nc_num==4:
            nc_char=int(nc_char) if nc_char else 1
            return name[:-nc_char] if len(name) > nc_char else name
        elif nc_num==5:
            return name
        elif nc_num==7:
            nc_char=int(nc_char) if nc_char else 1
            return name[:nc_char] if len(name) >= nc_char else name
        else:
            return name

    input_dir_path,dir_path=fix_directories(input_dir_path,dir_path)
    labfield=float(labfield)
    labfield_phi=float(labfield_phi)
    labfield_theta=float(labfield_theta)

    if magfile:
        magfile=resolve_file_name(magfile,input_dir_path)
        if not os.path.exists(magfile):
            print(f"-E- File not found:{magfile}")
            if return_middle_df:
                return False,pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame()
            else:
                return False,pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame()
    else:
        print("mag_file field is required option")
        if return_middle_df:
            return False,pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame()
        else:
            return False,pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame()

    if not experiment:
        print("experiment field is required option")
        if return_middle_df:
            return False,pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame()
        else:
            return False,pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame()

    samples_info=read_generic_file(magfile,False)
    
    if not samples_info:
        print("-E- No data read from file")
        if return_middle_df:
            return False,pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame()
        else:
            return False,pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame(),pd.DataFrame()

    specimens_list=list(samples_info.keys())
    MeasRecs,SpecRecs,SampRecs,SiteRecs,LocRecs=[],[],[],[],[]

    existing_samples=set()
    existing_sites=set()
    existing_locations=set()

    for specimen in specimens_list:
        if not specimen:
            continue
            
        measurement_lines=samples_info[specimen]

        SpecRec={}
        SpecRec['specimen']=specimen
        SpecRec['sample']=get_upper_level_name(specimen,sample_nc)
        SpecRec['citations']='This study'
        SpecRec['method_codes']=''

        sample_name=SpecRec['sample']
        if sample_name not in existing_samples:
            SampRec={}
            SampRec['sample']=sample_name
            SampRec['site']=get_upper_level_name(sample_name,site_nc)
            SampRec['citations']='This study'
            SampRec['method_codes']=''
            SampRecs.append(SampRec)
            existing_samples.add(sample_name)

        site_name=get_upper_level_name(sample_name,site_nc)
        if site_name not in existing_sites:
            SiteRec={}
            SiteRec['site']=site_name
            SiteRec['location']=location
            SiteRec['citations']='This study'
            SiteRec['method_codes']=''
            if lat:
                SiteRec['lat']=lat
            if lon:
                SiteRec['lon']=lon
            SiteRecs.append(SiteRec)
            existing_sites.add(site_name)

        if location not in existing_locations:
            LocRec={}
            LocRec['location']=location
            LocRec['citations']='This study'
            if lat:
                LocRec['lat_n']=lat
                LocRec['lat_s']=lat
            if lon:
                LocRec['lon_e']=lon
                LocRec['lon_w']=lon
            LocRecs.append(LocRec)
            existing_locations.add(location)
        
        SpecRecs.append(SpecRec)
        LP_this_specimen=[]
        this_specimen_treatments=[]  
        measurement_running_number=0
        MeasRecs_this_specimen=[]
        
        for measurement_line in measurement_lines:
            MeasRec={}
            MeasRec["specimen"]=specimen
            MeasRec["experiment"]=experiment  
            MeasRec["citations"]='This study'
            MeasRec["standard"]='u'
            MeasRec["quality"]='g'
            MeasRec["software_packages"]=get_version()
            MeasRec["description"]=""
            MeasRec["treat_step_num"]="%i" % measurement_running_number

            if 'moment' in measurement_line:
                MeasRec["magn_moment"]='%10.3e' % (float(measurement_line["moment"])*1e-3)
            
            
            MeasRec["meas_temp"]='273.'  

            treatment=[]
            treatment_code=str(measurement_line.get('treatment','0')).split(".")
            treatment.append(float(treatment_code[0]))
            if len(treatment_code)==1:
                treatment.append(0)
            else:
                treatment.append(float(treatment_code[1]))
            if experiment=='PI':
                row_labfield=labfield
                if 'lab_f' in measurement_line and measurement_line['lab_f']:
                    try:
                        row_labfield=float(measurement_line['lab_f'])
                    except (ValueError,TypeError):
                        row_labfield=labfield

                if float(treatment[1]) in [0.,3.]: 
                    MeasRec["treat_dc_field"]="0"
                    MeasRec["treat_dc_field_phi"]="0"
                    MeasRec["treat_dc_field_theta"]="0"
                elif row_labfield:
                    MeasRec["treat_dc_field"]='%8.3e' % (float(row_labfield))
                    MeasRec["treat_dc_field_phi"]="%.2f" % (float(labfield_phi))
                    MeasRec["treat_dc_field_theta"]="%.2f" % (float(labfield_theta))
                else:
                    MeasRec["treat_dc_field"]="0"
                    MeasRec["treat_dc_field_phi"]="0"
                    MeasRec["treat_dc_field_theta"]="0"

                MeasRec['treat_temp']="%.2f" % (treatment[0]+273.)
                MeasRec["treat_ac_field"]=""

                LP="LP-PI-TRM"
                if treatment[0]==0:
                    LT="LT-NO"  
                    LP="LP-PI-TRM"
                elif treatment[1]==0:
                    LT="LT-T-Z"
                elif treatment[1]==1 or treatment[1]==10:
                    LT="LT-T-I"
                elif treatment[1]==2 or treatment[1]==20: 
                    LT="LT-PTRM-I"
                    LP=LP+":"+"LP-PI-ALT-PTRM"
                elif treatment[1]==3 or treatment[1]==30: 
                    LP=LP+":"+"LP-PI-BT-MD"
                elif treatment[1]==4 or treatment[1]==40:
                    LT="LT-PTRM-AC"
                    LP=LP+":"+"LP-PI-BT-MD"
                else:
                    print(f"-E- unknown measurement code specimen {specimen} treatment {measurement_line.get('treatment')}")
                    continue

                this_specimen_treatments.append(float(measurement_line.get('treatment',0)))

                if LT=="LT-T-Z":
                    if float(treatment[0]+0.1) in this_specimen_treatments:
                        LP=LP+":"+"LP-PI-IZ"
                if LT=="LT-T-I":
                    if float(treatment[0]+0.0) in this_specimen_treatments:
                        LP=LP+":"+"LP-PI-ZI"
            
            elif experiment=='Demag':
                if 'treatment_type' in measurement_line and measurement_line['treatment_type']=='A':
                    MeasRec['treat_temp']="273."
                    MeasRec["treat_ac_field"]="%.3e" % (treatment[0]*1e-3)
                    LT="LT-AF-Z"
                    LP="LP-DIR-AF"
                elif 'treatment_type' in measurement_line and measurement_line['treatment_type']=='N':
                    MeasRec['treat_temp']="273."
                    MeasRec["treat_ac_field"]=""
                    LT="LT-NO"
                    LP=""
                else:
                    MeasRec['treat_temp']="%.2f" % (treatment[0]+273.)
                    MeasRec["treat_ac_field"]=""
                    LT="LT-T-Z"
                    LP="LP-DIR-T"
                
                MeasRec["treat_dc_field"]=""
                MeasRec["treat_dc_field_phi"]=""
                MeasRec["treat_dc_field_theta"]=""
            
            else:
                if float(measurement_line.get('treatment',0))==0:
                    LT="LT-NO"
                    LP=""
                    MeasRec['treat_temp']="273."
                    MeasRec["treat_ac_field"]=""
                    MeasRec["treat_dc_field"]=""
                    MeasRec["treat_dc_field_phi"]=""
                    MeasRec["treat_dc_field_theta"]=""
                else:
                    for key,value in measurement_line.items():
                        if key not in ['specimen','moment','treatment','treatment_type']:
                            MeasRec[key]=value
                    
                    LT=measurement_line.get('method_codes','LT-NO').split(':')[0] if 'LT-' in measurement_line.get('method_codes','') else "LT-NO"
                    LP=""

            if 'dec_s' in measurement_line and 'inc_s' in measurement_line:
                MeasRec['dir_dec']=measurement_line['dec_s']
                MeasRec['dir_inc']=measurement_line['inc_s']

            MeasRec["method_codes"]=LT+":"+LP if LP else LT
            MeasRec["method_codes"]=MeasRec["method_codes"].strip(":")

            if LP:
                for lp_code in LP.split(':'):
                    if lp_code and lp_code not in LP_this_specimen:
                        LP_this_specimen.append(lp_code)
            
            MeasRecs_this_specimen.append(MeasRec)
            measurement_running_number += 1
        
        if "LP-PI-ZI" in LP_this_specimen and "LP-PI-IZ" in LP_this_specimen:
            LP_this_specimen.remove("LP-PI-ZI")
            LP_this_specimen.remove("LP-PI-IZ")
            LP_this_specimen.append("LP-PI-BT-IZZI")

        for MeasRec in MeasRecs_this_specimen:
            method_codes=MeasRec["method_codes"].split(":")
            LT=""
            for code in method_codes:
                if code[:3]=="LT-":
                    LT=code
                    break
            MeasRec["method_codes"]=LT+":"+":".join(LP_this_specimen)
            MeasRec["method_codes"]=MeasRec["method_codes"].strip(":")
            MeasRecs.append(MeasRec)

    MeasOuts=measurements_methods3(MeasRecs,noave)

    measurements_df=pd.DataFrame(MeasOuts)
    specimens_df=pd.DataFrame(SpecRecs)
    samples_df=pd.DataFrame(SampRecs)
    sites_df=pd.DataFrame(SiteRecs)
    locations_df=pd.DataFrame(LocRecs)

    if not measurements_df.empty:
        magic_write(os.path.join(dir_path,meas_file),measurements_df,'measurements',dataframe=True)
    if not specimens_df.empty:
        magic_write(os.path.join(dir_path,spec_file),specimens_df,'specimens',dataframe=True)
    if not samples_df.empty:
        magic_write(os.path.join(dir_path,samp_file),samples_df,'samples',dataframe=True)
    if not sites_df.empty:
        magic_write(os.path.join(dir_path,site_file),sites_df,'sites',dataframe=True)
    if not locations_df.empty:
        magic_write(os.path.join(dir_path,loc_file),locations_df,'locations',dataframe=True)

    if return_middle_df:
        middle_df=make_midle_df(measurements_df)
        return True,measurements_df,specimens_df,samples_df,sites_df,locations_df,middle_df
    else:
        return True,measurements_df,specimens_df,samples_df,sites_df,locations_df


def generic_to_middle_df(magfile="",dir_path=".",experiment="",
                        sample_nc=[1,0],site_nc=[1,0],location="unknown",
                        lat="",lon="",input_dir_path="",
                        labfield=0,labfield_phi=0,labfield_theta=0):

    success,measurements_df,specimens_df,samples_df,sites_df,locations_df,middle_df=generic(
        magfile=magfile,
        dir_path=dir_path,
        experiment=experiment,
        sample_nc=sample_nc,
        site_nc=site_nc,
        location=location,
        lat=lat,
        lon=lon,
        input_dir_path=input_dir_path,
        labfield=labfield,
        labfield_phi=labfield_phi,
        labfield_theta=labfield_theta,
        return_middle_df=True
    )
    
    return success,middle_df


def make_midle_df_mqpint(measurements):

    specimens=list(measurements.specimen.unique())
    data_array=np.empty(shape=(20,0))
    logstring=''
    for specimen in specimens:
                araiblock,field=sortarai(measurements[measurements.specimen==specimen],specimen,Zdiff=False,version=3) 
                sitename=measurements[measurements.specimen==specimen].site.unique()
                first_Z,first_I,ptrm_check,ptrm_tail,zptrm_check,GammaChecks=araiblock 

                if len(first_Z)==0 or len(first_I)==0:
                    logstring += f'Specimen {specimen} skipped:no valid Z or I steps\n'
                    continue
                
                B_lab=np.full(len(first_Z),field) 
                m=len(first_Z)
                m_I=len(first_I)
                
                NRM_dec_max=first_Z[m-1][1]
                NRM_inc_max=first_Z[m-1][2]
                NRM_int_max=first_Z[m-1][3]
                PTRM_dec_max=first_I[m_I-1][1]
                PTRM_inc_max=first_I[m_I-1][2]
                PTRM_int_max=first_I[m_I-1][3]
                NRM_vector_max=dir2cart([NRM_dec_max,NRM_inc_max,NRM_int_max])
                PTRM_vector_max=dir2cart([PTRM_dec_max,PTRM_inc_max,PTRM_int_max])
                PTRM_vector_max=PTRM_vector_max-NRM_vector_max
                NRMS=[first_Z[i][3] for i in list(range(len(first_Z)))]
                first_Z=np.array(first_Z)
                first_I=np.array(first_I)

                sample=np.full(len(first_Z),measurements[measurements.specimen==specimen]['sample'].unique()[0]) #Get sample name
                site=np.full(len(first_Z),measurements[measurements.specimen==specimen].site.unique()[0]) #Get site name
                specarray=np.full(len(first_Z),specimen)
                temp_step=first_Z[:,0] 
                NRM=first_Z[:,3] 
                zbinary=first_Z[:,5]
                zbinary=zbinary.astype('object')
                zbinary[zbinary==1]='ZI'
                zbinary[zbinary==0]='IZ'
                steptype=zbinary
                PTRM=first_I[:,3] 
                PTRM_sigma=first_I[:,4]

                NRM_dec=first_Z[:,1]
                NRM_inc=first_Z[:,2]
                NRM_int=NRM
                NRM_sigma=first_Z[:,4]

                NRM_vector=dir2cart(np.array([NRM_dec,NRM_inc,NRM_int]).T)
                
                PTRM_vector=dir2cart(np.array([first_I[:,1],first_I[:,2],first_I[:,3]]).T)

                NRM_x=NRM_vector[:,0]
                NRM_y=NRM_vector[:,1]
                NRM_z=NRM_vector[:,2]

                PTRM_x=PTRM_vector[:,0]
                PTRM_y=PTRM_vector[:,1]
                PTRM_z=PTRM_vector[:,2]
                baseline_temp=np.full(len(specarray),np.nan)

                newarray=np.array([specarray,sample,site,NRM,PTRM,NRM_x,NRM_y,NRM_z,PTRM_x,PTRM_y,PTRM_z,NRM_sigma,PTRM_sigma,B_lab,steptype,temp_step,baseline_temp,NRM_dec,NRM_inc,NRM_int])
                data_array=np.concatenate((data_array,newarray),axis=1)

                ptrm_check=np.array(ptrm_check)
                try:
                    temp_step=ptrm_check[:,0]
                    
                except:
                    pass
                smallarray=data_array
                sample=np.full(len(ptrm_check),measurements[measurements.specimen==specimen]['sample'].unique()[0]) 
                site=np.full(len(ptrm_check),measurements[measurements.specimen==specimen].site.unique()[0])
                specarray=np.full(len(ptrm_check),specimen)
                B_lab=np.full(len(ptrm_check),field)
                try:
                    PTRM=ptrm_check[:,3]
                    PTRM_sigma=ptrm_check[:,4]

                except:
                    PTRM_sigma=np.full(len(ptrm_check),np.nan)

                intersect=data_array[:,(data_array[0]==specimen)&(np.isin(data_array[15].astype('float'),temp_step.astype('float')))]
                NRM_vector=np.array([intersect[5],intersect[6],intersect[7]])
                NRM_sigma=intersect[11]
                try:
                    PTRM_vector=dir2cart(np.array([ptrm_check[:,1],ptrm_check[:,2],ptrm_check[:,3]]).T)
                    PTRM_x=PTRM_vector[:,0]
                    PTRM_y=PTRM_vector[:,1]
                    PTRM_z=PTRM_vector[:,2]
                except:
                    pass
                NRM_x=NRM_vector[0]
                NRM_y=NRM_vector[1]
                NRM_z=NRM_vector[2]



                NRM=intersect[3]
                steptype=np.full(len(ptrm_check),'P')
                try:
                    baseline_temp=ptrm_check[:,-1]
                except:
                    baseline_temp=np.full(len(ptrm_check),np.nan)

                NRM_dec_check=intersect[17]
                NRM_inc_check=intersect[18]
                NRM_int_check=intersect[19]

                if len(NRM)==len(PTRM):
                    try:
                        newarray=np.array([specarray,sample,site,NRM,PTRM,NRM_x,NRM_y,NRM_z,PTRM_x,PTRM_y,PTRM_z,NRM_sigma,
                                        PTRM_sigma,B_lab,steptype,temp_step,baseline_temp,NRM_dec_check,NRM_inc_check,NRM_int_check])
                        data_array=np.concatenate((data_array,newarray),axis=1)
                    except:
                        pass
                else:
                    diff=np.setdiff1d(temp_step,intersect[15])
                    for i in diff:
                        logstring+='PTRM check at '+str(i)+'K has no corresponding zero field measurement,ignoring'+'\n'
                    newarray=np.array([specarray[temp_step!=diff],sample[temp_step!=diff],site[temp_step!=diff],NRM,PTRM[temp_step!=diff],NRM_x,NRM_y,NRM_z,PTRM_x[temp_step!=diff],PTRM_y[temp_step!=diff],PTRM_z[temp_step!=diff],NRM_sigma,PTRM_sigma[temp_step!=diff],B_lab[temp_step!=diff],steptype[temp_step!=diff],temp_step[temp_step!=diff],baseline_temp[temp_step!=diff],NRM_dec_check,NRM_inc_check,NRM_int_check])
                    data_array=np.concatenate((data_array,newarray),axis=1)

                ptrm_tail=np.array(ptrm_tail)

                if len(ptrm_tail)>1:
                    temp_step=ptrm_tail[:,0]
                    sample=np.full(len(ptrm_tail),measurements[measurements.specimen==specimen]['sample'].unique()[0]) 
                    site=np.full(len(ptrm_tail),measurements[measurements.specimen==specimen].site.unique()[0]) 
                    specarray=np.full(len(ptrm_tail),specimen)
                    B_lab=np.full(len(ptrm_tail),field)
                    intersect=data_array[:,(data_array[0]==specimen)&(np.isin(data_array[15].astype('float'),temp_step.astype('float')))&(data_array[14]!='P')]

                    NRM=ptrm_tail[:,3]
                    NRM_sigma=ptrm_tail[:,4]
                    NRM_vector=dir2cart(np.array([ptrm_tail[:,1],ptrm_tail[:,2],ptrm_tail[:,3]]).T)
                    PTRM_vector=np.array([intersect[8],intersect[9],intersect[10]])
                    PTRM_sigma=intersect[12]
                    PTRM_x=PTRM_vector[0]
                    PTRM_y=PTRM_vector[1]
                    PTRM_z=PTRM_vector[2]
                    NRM_x=NRM_vector[:,0]
                    NRM_y=NRM_vector[:,1]
                    NRM_z=NRM_vector[:,2]
                    PTRM=intersect[4]

                    steptype=np.full(len(ptrm_tail),'T')
                    baseline_temp=ptrm_tail[:,-1]

                    NRM_dec_tail=ptrm_tail[:,1]
                    NRM_inc_tail=ptrm_tail[:,2]
                    NRM_int_tail=ptrm_tail[:,3]

                    if len(PTRM)==len(NRM):
                        try:
                            newarray=np.array([specarray,sample,site,NRM,PTRM,NRM_x,NRM_y,NRM_z,PTRM_x,PTRM_y,PTRM_z,NRM_sigma,PTRM_sigma,B_lab,steptype,temp_step,baseline_temp,NRM_dec_tail,NRM_inc_tail,NRM_int_tail])
                            data_array=np.concatenate((data_array,newarray),axis=1)
                        except:
                            pass
                
                    else:
                        diff=np.setdiff1d(temp_step,intersect[15])
                        for i in diff:
                            logstring+='PTRM tail check at '+str(i)+'K has no corresponding in field measurement,ignoring'+'\n'
                        newarray=np.array([specarray[temp_step!=diff],sample[temp_step!=diff],site[temp_step!=diff],NRM[temp_step!=diff],PTRM,NRM_x[temp_step!=diff],NRM_y[temp_step!=diff],NRM_z[temp_step!=diff],PTRM_x,PTRM_y,PTRM_z,NRM_sigma[temp_step!=diff],PTRM_sigma,B_lab[temp_step!=diff],steptype[temp_step!=diff],temp_step[temp_step!=diff],baseline_temp[temp_step!=diff],NRM_dec_tail[temp_step!=diff],NRM_inc_tail[temp_step!=diff],NRM_int_tail[temp_step!=diff]])
                        data_array=np.concatenate((data_array,newarray),axis=1)

    temps=pd.DataFrame(data_array.T,columns=['specimen','sample','site','NRM','PTRM','NRM_x','NRM_y','NRM_z','PTRM_x','PTRM_y','PTRM_z','NRM_sigma','PTRM_sigma','B_lab','steptype','temp_step','baseline_temp','NRM_dec','NRM_inc','NRM_int'])
    
    return(temps,logstring)

def sortarai(datablock,s,Zdiff,**kwargs):
    if 'version' in list(kwargs.keys()) and kwargs['version']==3:
        dec_key,inc_key,csd_key='dir_dec','dir_inc','dir_csd'
        Mkeys=['magn_moment','magn_volume','magn_mass','magnitude','dir_csd']
        meth_key='method_codes'
        temp_key,dc_key='treat_temp','treat_dc_field'
        dc_theta_key,dc_phi_key='treat_dc_field_theta','treat_dc_field_phi'
        # convert dataframe to list of dictionaries
        datablock=datablock.to_dict('records')
    else:
        dec_key,inc_key,csd_key='measurement_dec','measurement_inc','measurement_csd'
        Mkeys=['measurement_magn_moment','measurement_magn_volume',
                 'measurement_magn_mass','measurement_magnitude']
        meth_key='magic_method_codes'
        temp_key,dc_key='treatment_temp','treatment_dc_field'
        dc_theta_key,dc_phi_key='treatment_dc_field_theta','treatment_dc_field_phi'
    first_Z,first_I,zptrm_check,ptrm_check,ptrm_tail=[],[],[],[],[]
    field,phi,theta="","",""
    starthere=0
    Treat_I,Treat_Z,Treat_PZ,Treat_PI,Treat_M=[],[],[],[],[]
    ISteps,ZSteps,PISteps,PZSteps,MSteps=[],[],[],[],[]
    GammaChecks=[]  
    rec=datablock[0]
    for key in Mkeys:
        if key in list(rec.keys()) and rec[key] != "":
            momkey=key
            break
    for k in range(len(datablock)):
        rec=datablock[k]
        temp=float(rec[temp_key])
        methcodes=[]
        tmp=rec[meth_key].split(":")
        for meth in tmp:
            methcodes.append(meth.strip())
        if 'LT-T-I' in methcodes and 'LP-TRM' not in methcodes and 'LP-PI-TRM' in methcodes:
            Treat_I.append(temp)
            ISteps.append(k)
            if field=="":
                field=float(rec[dc_key])
            if phi=="":
                phi=float(rec[dc_phi_key])
                theta=float(rec[dc_theta_key])
        if 'LT-NO' in methcodes:
            Treat_Z.append(temp)
            ZSteps.append(k)
        if 'LT-T-Z' in methcodes:
            Treat_Z.append(temp)
            ZSteps.append(k)
        if 'LT-PTRM-Z' in methcodes:
            Treat_PZ.append(temp)
            PZSteps.append(k)
        if 'LT-PTRM-I' in methcodes:
            Treat_PI.append(temp)
            PISteps.append(k)
        if 'LT-PTRM-MD' in methcodes:
            Treat_M.append(temp)
            MSteps.append(k)
        if 'LT-NO' in methcodes:
            dec=float(rec[dec_key])
            inc=float(rec[inc_key])
            str=float(rec[momkey])
            if csd_key not in rec.keys():
                sig= np.radians(2)*np.sqrt(3)/np.sqrt(2)*str
            elif rec[csd_key]!=None:
                sig=np.radians(float(rec[csd_key]))*np.sqrt(3)/np.sqrt(2)*str
            else:
                sig= np.radians(2)*np.sqrt(3)/np.sqrt(2)*str
            first_I.append([273,0.,0.,0.,0.,1])
            first_Z.append([273,dec,inc,str,sig,1])  
    for temp in Treat_I: 
        if temp in Treat_Z: 
            istep=ISteps[Treat_I.index(temp)]
            irec=datablock[istep]
            methcodes=[]
            tmp=irec[meth_key].split(":")
            for meth in tmp:
                methcodes.append(meth.strip())
            brec=datablock[istep - 1]
            zstep=ZSteps[Treat_Z.index(temp)]
            zrec=datablock[zstep]
            if "LP-PI-TRM-IZ" in methcodes:
                ZI=0
            else:
                ZI=1
            dec=float(zrec[dec_key])
            inc=float(zrec[inc_key])
            str=float(zrec[momkey])
            if csd_key not in rec.keys():
                sig= np.radians(2)*np.sqrt(3)/np.sqrt(2)*str
            elif rec[csd_key]!=None:

                sig=np.radians(float(rec[csd_key]))*np.sqrt(3)/np.sqrt(2)*str
            else:
                sig= np.radians(2)*np.sqrt(3)/np.sqrt(2)*str
            first_Z.append([temp,dec,inc,str,sig,ZI])

            idec=float(irec[dec_key])
            iinc=float(irec[inc_key])
            istr=float(irec[momkey])
            X=dir2cart([idec,iinc,istr])
            BL=dir2cart([dec,inc,str])
            I=X-BL
            # A horizontal difference still contributes to the full vector magnitude.
            if I[2] != 0 or (not Zdiff and np.any(I[:2])):
                iDir=cart2dir(I)
                if csd_key not in rec.keys():
                    isig= np.radians(2)*np.sqrt(3)/np.sqrt(2)*str
                elif rec[csd_key]!=None:
                    isig=np.radians(float(rec[csd_key]))*np.sqrt(3)/np.sqrt(2)*istr
                else:
                    isig=np.radians(2)*np.sqrt(3)/np.sqrt(2)*istr
                isig=np.sqrt(isig**2+sig**2)

                if Zdiff==0:
                    first_I.append([temp,iDir[0],iDir[1],iDir[2],isig,ZI])
                else:
                    first_I.append([temp,0.,0.,I[2],0.,isig,ZI])

                gamma=angle([iDir[0],iDir[1]],[phi,theta])
            else:
                first_I.append([temp,0.,0.,0.,0.,ZI])
                gamma=0.0
            if 180. - gamma < gamma:
                gamma=180. - gamma
            GammaChecks.append([temp - 273.,gamma])
    for temp in Treat_PI: 
        step=PISteps[Treat_PI.index(temp)]
        rec=datablock[step]
        dec=float(rec[dec_key])
        inc=float(rec[inc_key])
        str=float(rec[momkey])
        brec=datablock[step - 1]  
        btemp=float(brec[temp_key])
        pdec=float(brec[dec_key])
        pinc=float(brec[inc_key])
        pint=float(brec[momkey])
        X=dir2cart([dec,inc,str])
        prevX=dir2cart([pdec,pinc,pint])
        I=[]
        for c in range(3):
            I.append(X[c] - prevX[c])
        dir1=cart2dir(I)
        if csd_key not in rec.keys():
            sig= np.radians(2)*np.sqrt(3)/np.sqrt(2)*str
            psig=np.radians(2)*np.sqrt(3)/np.sqrt(2)*dir1[2]
        elif rec[csd_key]!=None:
            sig=np.radians(float(rec[csd_key]))*np.sqrt(3)/np.sqrt(2)*str
            psig=np.radians(float(brec[csd_key]))*np.sqrt(3)/np.sqrt(2)*dir1[2]
        else:
            sig=np.radians(2)*np.sqrt(3)/np.sqrt(2)*str
            psig=np.radians(2)*np.sqrt(3)/np.sqrt(2)*dir1[2]
        psig=np.sqrt(sig**2+psig**2)
        if Zdiff==0:
            ptrm_check.append([temp,dir1[0],dir1[1],dir1[2],sig,btemp])
        else:
            ptrm_check.append([temp,0.,0.,I[2]],sig)
    for temp in Treat_PZ:
        logstring+= str(temp)
        step=PZSteps[Treat_PZ.index(temp)]
        rec=datablock[step]
        dec=float(rec[dec_key])
        inc=float(rec[inc_key])
        str=float(rec[momkey])
        brec=datablock[step - 1]
        btemp=float(brec[temp_key])
        pdec=float(brec[dec_key])
        pinc=float(brec[inc_key])
        pint=float(brec[momkey])
        X =dir2cart([dec,inc,str])
        prevX=dir2cart([pdec,pinc,pint])
        I=[]
        for c in range(3):
            I.append(X[c] - prevX[c])
        dir2=cart2dir(I)
        if csd_key not in rec.keys():
            sig= np.radians(2)*np.sqrt(3)/np.sqrt(2)*str
            psig=np.radians(2)*np.sqrt(3)/np.sqrt(2)*dir1[2]
        elif rec[csd_key]!=None:
            sig=np.ra.IZZIxydatadians(float(rec[csd_key]))*np.sqrt(3)/np.sqrt(2)*str
            psig= np.radians(float(brec[csd_key]))*np.sqrt(3)/np.sqrt(2)*dir2[2]
        else:
            sig=np.radians(2)*np.sqrt(3)/np.sqrt(2)*str
            psig=np.radians(2)*np.sqrt(3)/np.sqrt(2)*dir1[2]
        psig=np.sqrt(sig**2+psig**2)
        zptrm_check.append([temp,dir2[0],dir2[1],dir2[2],psig,btemp])

    for temp in Treat_M:

        step=MSteps[Treat_M.index(temp)]
        rec=datablock[step]
        dec=float(rec[dec_key])
        inc=float(rec[inc_key])
        str=float(rec[momkey])
        brec=datablock[step - 1] 
        btemp=float(brec[temp_key])
        if csd_key not in rec.keys():
            sig= np.radians(2)*np.sqrt(3)/np.sqrt(2)*str
        elif rec[csd_key]!=None:
            sig=np.radians(float(rec[csd_key]))*np.sqrt(3)/np.sqrt(2)*str
        else:
            sig=np.radians(2)*np.sqrt(3)/np.sqrt(2)*str
        if temp in Treat_Z:
            step=ZSteps[Treat_Z.index(temp)]
            brec=datablock[step]
            pint=float(brec[momkey])
#        X=dir2cart([dec,inc,str])
#        prevX=dir2cart([pdec,pinc,pint])
#        I=[]
#        for c in range(3):I.append(X[c]-prevX[c])
#        d=cart2dir(I)
#        ptrm_tail.append([temp,d[0],d[1],d[2]])
            # difference - if negative,negative tail!
            ptrm_tail.append([temp,dec,inc,str,sig,btemp])
        else:
            logstring+=s+ '  has a tail check with no first zero field step - check input file! for step'+str( temp - 273.)+'\n'
            print(logstring)
#
# final check
#
    if len(first_Z) != len(first_I):
        logstring+=" Something wrong with this specimen! Better fix it or delete it "
        print(logstring)
    araiblock=(first_Z,first_I,ptrm_check,
                 ptrm_tail,zptrm_check,GammaChecks)
    return araiblock,field


def get_version():
    """Get software version string"""
    return "V1.0"

    
def is_null(value,zero_as_null=True):
    if value is None or value=='' or pd.isna(value):
        return True
    if zero_as_null and value==0:
        return True
    return False

# def not_null(value,zero_as_null=False):
#     return not is_null(value,zero_as_null)

# def stringify_col(df,col_name):
#     if col_name in df.columns:
#         df[col_name]=df[col_name].astype(str)
#     return df    
    
def general2araidf(magfile=None,magicpath='.',experiment="PI",
                   sample_nc=[1,0],site_nc=[1,0],location="unknown",
                   lat="",lon="",labfield=0,labfield_phi=0,labfield_theta=0,
                   generate_magic_files=False,magicdir=None,
                   return_measurements=False):

    loglist=[]
    infolist=[pd.DataFrame(),pd.DataFrame(),[]]
    temp_dir=None

    if magicpath is None:
        magicpath='.'

    if magfile is not None:

        if not os.path.exists(magfile):
            loglist.append(f"Error:File not found:{magfile}")
            if return_measurements:
                return pd.DataFrame(),infolist,loglist,pd.DataFrame()
            return pd.DataFrame(),infolist,loglist

        file_ext=os.path.splitext(magfile)[1].lower()
        if file_ext not in ['.xlsx','.xls','.csv','.txt']:
            loglist.append(f"Error:Unsupported file format:{file_ext}")
            loglist.append("Supported formats:Excel (.xlsx,.xls),CSV (.csv),TXT (.txt)")
            if return_measurements:
                return pd.DataFrame(),infolist,loglist,pd.DataFrame()
            return pd.DataFrame(),infolist,loglist
        
        loglist.append(f"Converting {os.path.basename(magfile)} to AraiDF format...")

        if magicdir:
            work_dir=magicdir
        elif magicpath and magicpath != '.':
            work_dir=magicpath
        else:
            work_dir='.'
        
        if not os.path.exists(work_dir):
            os.makedirs(work_dir)

        
        try:

            result=generic(
                magfile=magfile,
                dir_path=work_dir,
                meas_file="measurements.txt",
                spec_file="specimens.txt",
                samp_file="samples.txt",
                site_file="sites.txt",
                loc_file="locations.txt",
                experiment=experiment,
                sample_nc=sample_nc,
                site_nc=site_nc,
                location=location,
                lat=lat,
                lon=lon,
                labfield=labfield,
                labfield_phi=labfield_phi,
                labfield_theta=labfield_theta,
                return_middle_df=False
            )
            
            success=result[0]
            if not success:
                loglist.append("Error:Failed to convert input file to MagIC format")
                if return_measurements:
                    return pd.DataFrame(),infolist,loglist,pd.DataFrame()
                return pd.DataFrame(),infolist,loglist
            
            measurements_df=result[1]
            
            if measurements_df.empty:
                loglist.append("Error:No measurements data generated")
                if return_measurements:
                    return pd.DataFrame(),infolist,loglist,pd.DataFrame()
                return pd.DataFrame(),infolist,loglist
            
            loglist.append(f"Successfully converted to MagIC format:{len(measurements_df)} measurements")
            magicpath=work_dir
            
        except Exception as e:
            loglist.append(f"Error during file conversion:{str(e)}")
            if temp_dir and os.path.exists(temp_dir):
                try:
                    shutil.rmtree(temp_dir)
                except:
                    pass
            if return_measurements:
                return pd.DataFrame(),infolist,loglist,pd.DataFrame()
            return pd.DataFrame(),infolist,loglist

    if not magicpath or not os.path.exists(magicpath):
        loglist.append(f"Error:MagIC directory not found:{magicpath}")
        if return_measurements:
            return pd.DataFrame(),infolist,loglist,pd.DataFrame()
        return pd.DataFrame(),infolist,loglist

    try:
        status,measurements=add_sites_to_meas_table(magicpath)
        
        if not status:
            loglist.append(f"Error:{measurements}")
            if return_measurements:
                return pd.DataFrame(),infolist,loglist,pd.DataFrame()
            return pd.DataFrame(),infolist,loglist

        try:
            measurements=measurements[measurements.specimen.str.contains('#')==False]
        except AttributeError:
            loglist.append("Error:No valid MagIC data files found")
            if return_measurements:
                return pd.DataFrame(),infolist,loglist,pd.DataFrame()
            return pd.DataFrame(),infolist,loglist

        pi_measurements=measurements[measurements.method_codes.str.contains('LP-PI-TRM',na=False)]
        
        if pi_measurements.empty:
            loglist.append("Warning:No PI experiment data found")
            if return_measurements:
                return pd.DataFrame(),infolist,loglist,measurements
            return pd.DataFrame(),infolist,loglist

        araidf,output=make_midle_df_mqpint(pi_measurements)
        loglist.append(output)

        araidf=araidf.dropna(subset=['site'])

        if not araidf.empty:
            araidf['temp_step']=araidf['temp_step'].astype(float) - 273
            araidf['baseline_temp']=araidf['baseline_temp'].astype(float) - 273
            loglist.append(f" Successfully generated AraiDF:{len(araidf)} data points")
            loglist.append(f"  Specimens:{araidf['specimen'].nunique()}")
            loglist.append(f"  Sites:{araidf['site'].nunique()}")
        else:
            loglist.append("Warning:AraiDF is empty after processing")

        def read_magic_file(filename):
            try:
                filepath=os.path.join(magicpath,filename)
                return pd.read_csv(filepath,sep='\t',skiprows=1)
            except:
                return pd.DataFrame()
        
        sitesinfor=read_magic_file('sites.txt')
        specimeninfor=read_magic_file('specimens.txt')
        criteriainfor=read_magic_file('criteria.txt')
        infolist=[sitesinfor,specimeninfor,criteriainfor]
        
    except Exception as e:
        loglist.append(f"Error generating AraiDF:{str(e)}")
        import traceback
        loglist.append(traceback.format_exc())
        if return_measurements:
            return pd.DataFrame(),infolist,loglist,pd.DataFrame()
        return pd.DataFrame(),infolist,loglist
    
    finally:
  
        if magfile is not None and not generate_magic_files and temp_dir:
            try:
                if os.path.exists(temp_dir):
                    shutil.rmtree(temp_dir)
            except:
                pass

    if return_measurements:
        return araidf,infolist,loglist,measurements
    return araidf,infolist,loglist

def read_input_file(filepath):
    return read_table_file(filepath)

def get_upper_level_name(name,nc):
    nc_num,nc_char=int(nc[0]),int(nc[1])
    if nc_num==1:
        return name
    elif nc_num==2:
        return name[:-1] if len(name) > 1 else name
    elif nc_num==4:
        return name[:-nc_char] if len(name) > nc_char else name
    elif nc_num==7:
        return name[:nc_char] if len(name) >= nc_char else name
    return name
def df_to_measurements(df,labfield,labfield_phi,labfield_theta,sample_nc,site_nc):
    MeasRecs=[]
    specimens=df['specimen'].unique()
    for specimen in specimens:
        spec_data=df[df['specimen']==specimen].reset_index(drop=True)
        sample=get_upper_level_name(specimen,sample_nc)
        site=get_upper_level_name(sample,site_nc)
        
        for idx,row in spec_data.iterrows():
            treatment=float(row['treatment'])
            temp_K=int(treatment)+273 
            decimal=round((treatment % 1)*10)
            

            row_labfield=0
            if 'lab_f' in row.index and pd.notna(row['lab_f']):
                try:
                    row_labfield=float(row['lab_f'])
                except (ValueError,TypeError):
                    row_labfield=0
            if row_labfield==0 and labfield:
                row_labfield=labfield
            
            MeasRec={
                'specimen':specimen,
                'sample':sample,
                'site':site,
                'treat_temp':str(temp_K),
                'treat_dc_field_phi':str(labfield_phi),
                'treat_dc_field_theta':str(labfield_theta),
                'dir_dec':str(row['dec_s']),
                'dir_inc':str(row['inc_s']),
                #moment type
                'magn_moment':'%.4g' % (float(row['moment'])* 1e-3), # Four significant digits.
                #'magn_moment':'%10.3e' % (float(row['moment'])*1e-3),
                #'magn_moment':str(row['moment']*1e-3),
                #'magn_moment':str(row['moment']),
            }
            
    
            if decimal in [0,3]:
                MeasRec['treat_dc_field']='0'
                MeasRec['treat_dc_field_phi']='0'
                MeasRec['treat_dc_field_theta']='0'
            elif row_labfield:
                MeasRec['treat_dc_field']='%8.3e' % (float(row_labfield))
            else:
                MeasRec['treat_dc_field']='0'
            
            # Assign the method codes.
            if decimal==0:
                MeasRec['method_codes']='LP-PI-TRM:LT-T-Z'
            elif decimal==1:
                MeasRec['method_codes']='LP-PI-TRM:LT-T-I'
            elif decimal==2:
                MeasRec['method_codes']='LP-PI-TRM:LT-PTRM-I'
            elif decimal==3:
                MeasRec['method_codes']='LP-PI-TRM:LT-PTRM-MD'
            elif decimal==4:
                MeasRec['method_codes']='LP-PI-TRM:LT-PTRM-AC'
            else:
                MeasRec['method_codes']='LP-PI-TRM:LT-T-Z'

            if treatment==0:
                MeasRec['method_codes']='LP-PI-TRM:LT-NO'
                MeasRec['treat_temp']='273'
                MeasRec['treat_dc_field']='0'
                MeasRec['treat_dc_field_phi']='0'
                MeasRec['treat_dc_field_theta']='0'
            
            MeasRecs.append(MeasRec)
    
    return pd.DataFrame(MeasRecs)

def measurements_to_araidf(measurements_df,labfield):
    """Convert a measurements DataFrame to AraiDF format."""
    if measurements_df.empty:
        return pd.DataFrame(),"Empty measurements DataFrame"
    
    if 'site' not in measurements_df.columns:
        return pd.DataFrame(),"Missing 'site' column in measurements"

    pi_meas=measurements_df[measurements_df['method_codes'].str.contains('LP-PI-TRM',na=False)]
    
    if pi_meas.empty:
        return pd.DataFrame(),"No PI experiment data found"
    
    araidf,logstring=make_midle_df_mqpint(pi_meas)
    
    if not araidf.empty:
        araidf['temp_step']=araidf['temp_step'].astype(float) - 273
    
    return araidf,logstring

def irresettype_convert(R1_file,R2_file,labf_file=None,labfield=0,labfield_phi=0,labfield_theta=0,
                        sample_nc=[1,0],site_nc=[1,0]):

    def check_needs_completion(df):
        if 'treatment' not in df.columns:
            return False
        treatments=df['treatment'].dropna()
        for t in treatments:
            decimal_part=str(t).split('.')[-1] if '.' in str(t) else '0'
            if decimal_part in ['1','10','2','20','3','30','4','40']:
                return False
        return True
    
    def read_labf_file(labf_path):

        if not labf_path or not os.path.exists(labf_path):
            return None

        try:
            labf_df=read_table_file(labf_path)

            required_cols=['specimen','lab_f']
            for col in required_cols:
                if col not in labf_df.columns:
                    print(f"Warning:labf file missing required column '{col}'")
                    return None
            
            return labf_df
        except Exception as e:
            print(f"Error reading labf file:{str(e)}")
            return None
    
    def merge_labf_to_df(data_df,labf_df,loglist,file_label):
        if labf_df is None or data_df.empty:
            return data_df
        
        data_df=data_df.copy()

        data_specimens=set(data_df['specimen'].unique())
        labf_specimens=set(labf_df['specimen'].unique())

        missing_specimens=data_specimens - labf_specimens
        if missing_specimens:
            print(f"Warning ({file_label}):The following specimens have no lab_f match:{missing_specimens}")
            loglist.append(f"Warning:{len(missing_specimens)} specimens without lab_f:{missing_specimens}")
        labf_grouped=labf_df.groupby('specimen')['lab_f'].nunique()
        multi_labf_specimens=labf_grouped[labf_grouped > 1].index.tolist()
        if multi_labf_specimens:
            print(f"Warning ({file_label}):The following specimens have multiple different lab_f values:{multi_labf_specimens}")
            loglist.append(f"Warning:{len(multi_labf_specimens)} specimens with multiple lab_f values:{multi_labf_specimens}")
            for spec in multi_labf_specimens:
                values=labf_df[labf_df['specimen']==spec]['lab_f'].unique()
                print(f"  - {spec}:{values}")
        matched_specimens=data_specimens & labf_specimens
        if matched_specimens==data_specimens and not multi_labf_specimens:
            print(f"Info ({file_label}):All {len(data_specimens)} specimens have unique lab_f matches.")
            loglist.append(f"Info:All {len(data_specimens)} specimens have unique lab_f matches.")
        labf_map=labf_df.drop_duplicates(subset='specimen',keep='first').set_index('specimen')['lab_f'].to_dict()

        data_df['lab_f']=data_df['specimen'].map(labf_map)
        
        return data_df
    
    def complete_irreset_data(base_df,ref_df):
        base_demag=dir2cart(base_df[['dec_s','inc_s','moment']].values)
        ref_demag=dir2cart(ref_df[['dec_s','inc_s','moment']].values)
        
        base_df=base_df.copy()
        ref_df_copy=ref_df.copy()
        base_df[['x','y','z']]=base_demag
        ref_df_copy[['x','y','z']]=ref_demag
        
        final_table=pd.DataFrame()
        
        for spec in ref_df_copy['specimen'].unique():
            subdata_base=base_df[base_df['specimen']==spec].reset_index(drop=True)
            subdata_ref=ref_df_copy[ref_df_copy['specimen']==spec].reset_index(drop=True)

            ref_zero_xyz=subdata_ref.loc[subdata_ref['treatment']==0,['x','y','z']].values
            if len(ref_zero_xyz)==0:
                continue
            subdata_minus_xyz=ref_zero_xyz - subdata_ref[['x','y','z']].values
            
            subdata_xyz=subdata_base[['x','y','z']].values+subdata_minus_xyz
            subdata_dir=cart2dir(subdata_xyz)

            cols=['specimen','treatment']
            if 'treatment_type' in subdata_ref.columns:
                cols.append('treatment_type')
            if 'lab_f' in subdata_ref.columns:
                cols.append('lab_f')
            ptrm_steps=subdata_ref[cols].copy()
            ptrm_steps['treatment']=ptrm_steps['treatment']+0.1
            
            if isinstance(subdata_dir,list):
                subdata_dir=np.array([subdata_dir])
            if subdata_dir.ndim==1:
                subdata_dir=subdata_dir.reshape(1,-1)
            ptrm_steps[['dec_s','inc_s','moment']]=subdata_dir
            final_table=pd.concat([final_table,ptrm_steps],ignore_index=True)
        
        final_table=final_table[final_table['treatment'] != 0.1]
        
        base_no_xyz=base_df.drop(columns=['x','y','z'])
        final_table=pd.concat([final_table,base_no_xyz],ignore_index=True)
        final_table=final_table.sort_values(['specimen','treatment']).reset_index(drop=True)
        return final_table
#---------------------------------------------
    R1_loglist,R2_loglist=[],[]
    empty_infolist=[pd.DataFrame(),pd.DataFrame(),[]]
    
    def make_empty_results():
        return (
            pd.DataFrame(),
            empty_infolist,
            list(R1_loglist),
            pd.DataFrame(),
            empty_infolist,
            list(R2_loglist),
        )
    
    try:
        R1_df=read_input_file(R1_file)
        R2_df=read_input_file(R2_file)
        R1_loglist.append(f"Loaded R1:{os.path.basename(R1_file)}")
        R2_loglist.append(f"Loaded R2:{os.path.basename(R2_file)}")
        r1_summary=summarize_input_dataframe(R1_df,R1_file)
        r2_summary=summarize_input_dataframe(R2_df,R2_file)
        R1_loglist.append(
            f"R1 summary:rows={r1_summary['rows']},missing={r1_summary['missing'] or 'none'},columns={r1_summary['columns']}"
        )
        R2_loglist.append(
            f"R2 summary:rows={r2_summary['rows']},missing={r2_summary['missing'] or 'none'},columns={r2_summary['columns']}"
        )
    except Exception as e:
        R1_loglist.append(f"Error reading files:{str(e)}")
        R2_loglist.append(f"Error reading files:{str(e)}")
        return make_empty_results()

    required_columns={'specimen','treatment','treatment_type','moment','dec_s','inc_s'}
    missing_r1=sorted(required_columns - set(R1_df.columns))
    missing_r2=sorted(required_columns - set(R2_df.columns))
    if missing_r1 or missing_r2:
        if missing_r1:
            R1_loglist.append(f"Error:missing required columns in R1:{missing_r1}")
        if missing_r2:
            R2_loglist.append(f"Error:missing required columns in R2:{missing_r2}")
        return make_empty_results()

    labf_df=None
    if labf_file:
        labf_df=read_labf_file(labf_file)
        if labf_df is not None:
            R1_loglist.append(f"Loaded labf file:{os.path.basename(labf_file)}")
            R2_loglist.append(f"Loaded labf file:{os.path.basename(labf_file)}")

            R1_df=merge_labf_to_df(R1_df,labf_df,R1_loglist,"R1")
            R2_df=merge_labf_to_df(R2_df,labf_df,R2_loglist,"R2")
        else:
            R1_loglist.append(f"Warning:Failed to load labf file:{labf_file}")
            R2_loglist.append(f"Warning:Failed to load labf file:{labf_file}")
    
    needs_completion=check_needs_completion(R1_df) and check_needs_completion(R2_df)
    
    if needs_completion:
        R1_loglist.append("Detected ipRESET format (only .0 treatments),auto-completing...")
        R2_loglist.append("Detected ipRESET format (only .0 treatments),auto-completing...")
        
        try:
            completed_R1_df=complete_irreset_data(R1_df,R1_df)
            R1_loglist.append(f"R1 data completion:{len(completed_R1_df)} records")
            
            completed_R2_df=complete_irreset_data(R2_df,R2_df)
            R2_loglist.append(f"R2 data completion:{len(completed_R2_df)} records")
            
            completed_R1_df['moment']=completed_R1_df['moment'].apply(lambda x:float('%.4g' % float(x)))
            completed_R2_df['moment']=completed_R2_df['moment'].apply(lambda x:float('%.4g' % float(x))) 
            
            R1_meas=df_to_measurements(completed_R1_df,labfield,labfield_phi,labfield_theta,sample_nc,site_nc)
            R2_meas=df_to_measurements(completed_R2_df,labfield,labfield_phi,labfield_theta,sample_nc,site_nc)
            
            R1_temps,R1_log=measurements_to_araidf(R1_meas,labfield)
            R1_loglist.append(R1_log)
            
            R2_temps,R2_log=measurements_to_araidf(R2_meas,labfield)
            R2_loglist.append(R2_log)
            
        except Exception as e:
            R1_loglist.append(f"Error during completion:{str(e)}")
            import traceback
            R1_loglist.append(traceback.format_exc())
            R2_loglist.append(f"Error during completion:{str(e)}")
            return make_empty_results()
    else:
        R1_loglist.append("Standard format detected (has .1/.2/.3/.4 treatments)")
        R2_loglist.append("Standard format detected (has .1/.2/.3/.4 treatments)")
        
        R1_meas=df_to_measurements(R1_df,labfield,labfield_phi,labfield_theta,sample_nc,site_nc)
        R1_temps,R1_log=measurements_to_araidf(R1_meas,labfield)
        R1_loglist.append(R1_log)
        
        R2_meas=df_to_measurements(R2_df,labfield,labfield_phi,labfield_theta,sample_nc,site_nc)
        R2_temps,R2_log=measurements_to_araidf(R2_meas,labfield)
        R2_loglist.append(R2_log)
    
    R1_infolist=[pd.DataFrame(),pd.DataFrame(),[]]
    R2_infolist=[pd.DataFrame(),pd.DataFrame(),[]]
    
    return R1_temps,R1_infolist,R1_loglist,R2_temps,R2_infolist,R2_loglist
# if __name__=="__main__":
#     dm=DataModel()
#     raw=dm.get_dm_online()
#     dm.cache_data_model(raw)

def coetype_convert(data_file,labf_file=None,labfield=0,labfield_phi=0,labfield_theta=0,
                    sample_nc=[1,0],site_nc=[1,0]):

    def read_labf_file(labf_path):
        if not labf_path or not os.path.exists(labf_path):
            return None
        
        file_ext=os.path.splitext(labf_path)[1].lower()
        try:
            if file_ext in ['.xlsx','.xls']:
                labf_df=pd.read_excel(labf_path)
            elif file_ext=='.csv':
                labf_df=pd.read_csv(labf_path)
            elif file_ext=='.txt':
                labf_df=pd.read_csv(labf_path,sep='\t')
            else:
                labf_df=pd.read_csv(labf_path,sep='\t')
            required_cols=['specimen','lab_f']
            for col in required_cols:
                if col not in labf_df.columns:
                    print(f"Warning:labf file missing required column '{col}'")
                    return None
            
            return labf_df
        except Exception as e:
            print(f"Error reading labf file:{str(e)}")
            return None
    
    def merge_labf_to_df(data_df,labf_df,loglist):
        if labf_df is None or data_df.empty:
            return data_df
        
        data_df=data_df.copy()

        data_specimens=set(data_df['specimen'].unique())
        labf_specimens=set(labf_df['specimen'].unique())

        missing_specimens=data_specimens - labf_specimens
        if missing_specimens:
            print(f"Warning:The following specimens have no lab_f match:{missing_specimens}")
            loglist.append(f"Warning:{len(missing_specimens)} specimens without lab_f:{missing_specimens}")

        labf_grouped=labf_df.groupby('specimen')['lab_f'].nunique()
        multi_labf_specimens=labf_grouped[labf_grouped > 1].index.tolist()
        if multi_labf_specimens:
            print(f"Warning:The following specimens have multiple different lab_f values:{multi_labf_specimens}")
            loglist.append(f"Warning:{len(multi_labf_specimens)} specimens with multiple lab_f values:{multi_labf_specimens}")

            for spec in multi_labf_specimens:
                values=labf_df[labf_df['specimen']==spec]['lab_f'].unique()
                print(f"  - {spec}:{values}")

        matched_specimens=data_specimens & labf_specimens
        if matched_specimens==data_specimens and not multi_labf_specimens:
            print(f"Info:All {len(data_specimens)} specimens have unique lab_f matches.")
            loglist.append(f"Info:All {len(data_specimens)} specimens have unique lab_f matches.")
        

        labf_map=labf_df.drop_duplicates(subset='specimen',keep='first').set_index('specimen')['lab_f'].to_dict()

        data_df['lab_f']=data_df['specimen'].map(labf_map)
        
        return data_df
    
    loglist=[]
    empty_infolist=[pd.DataFrame(),pd.DataFrame(),[]]
    empty_result=(pd.DataFrame(),empty_infolist,[])
    
    try:
        df=read_input_file(data_file)
        loglist.append(f"Loaded file:{os.path.basename(data_file)}")
        loglist.append(f"Total records:{len(df)}")
    except Exception as e:
        loglist.append(f"Error reading file:{str(e)}")
        return empty_result

    labf_df=None
    if labf_file:
        labf_df=read_labf_file(labf_file)
        if labf_df is not None:
            loglist.append(f"Loaded labf file:{os.path.basename(labf_file)}")
            df=merge_labf_to_df(df,labf_df,loglist)
        else:
            loglist.append(f"Warning:Failed to load labf file:{labf_file}")
    
    try:
        meas_df=df_to_measurements(df,labfield,labfield_phi,labfield_theta,sample_nc,site_nc)
        loglist.append(f"Converted to measurements format:{len(meas_df)} records")

        temps,log=measurements_to_araidf(meas_df,labfield)
        loglist.append(log)
        
        if not temps.empty:
            loglist.append(f"Successfully generated AraiDF:{len(temps)} records")
        
    except Exception as e:
        loglist.append(f"Error during conversion:{str(e)}")
        import traceback
        loglist.append(traceback.format_exc())
        return empty_result
    
    infolist=[pd.DataFrame(),pd.DataFrame(),[]]
    
    return temps,infolist,loglist

def compare_dfs(df1,df2,verbose=True):

    if df1.shape != df2.shape:
        if verbose:
            print(f"Different shapes:df1={df1.shape},df2={df2.shape}")
        return False
    if list(df1.columns) != list(df2.columns):
        if verbose:
            print("Column names/order differ:")
            print("df1:",list(df1.columns))
            print("df2:",list(df2.columns))
        return False
    if not df1.index.equals(df2.index):
        if verbose:
            print("Indices differ")
        return False
    if not (df1.dtypes==df2.dtypes).all():
        if verbose:
            print("Column dtypes differ:")
            print(pd.DataFrame({"df1":df1.dtypes,"df2":df2.dtypes}))
        return False

    if not df1.equals(df2):
        if verbose:
            print("Content differs. Showing first differences:")
            diff=(df1 != df2) & ~(df1.isna() & df2.isna())
            rows,cols=np.where(diff.values)

            for r,c in list(zip(rows,cols))[:10]:
                col=df1.columns[c]
                idx=df1.index[r]
                print(f"- Difference at row '{idx}',column '{col}':df1={df1.at[idx,col]},df2={df2.at[idx,col]}")
        return False

    if verbose:
        print("DataFrames are completely identical.")
    return True
