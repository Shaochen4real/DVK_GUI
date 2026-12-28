

import math

import numpy


def get_zdata_segment(zdata,temperatures,tmin,tmax):

    lower_bound=temperatures.index(tmin)
    upper_bound=temperatures.index(tmax)
    return zdata[lower_bound : upper_bound+1]


def get_cart_primes_and_means(zdata_segment,anchored=True):

    zdata=numpy.array(zdata_segment,dtype=float)
    X1,X2,X3=zdata[:,0],zdata[:,1],zdata[:,2]
    means=list(numpy.mean(zdata.T,axis=1))
    if anchored:
        X1_p,X2_p,X3_p=list(X1),list(X2),list(X3)
    else:
        X1_p=list(X1-means[0])
        X2_p=list(X2-means[1])
        X3_p=list(X3-means[2])
    return {
        "X1_prime": X1_p,
        "X2_prime": X2_p,
        "X3_prime": X3_p,
        "X1": X1,
        "X2": X2,
        "X3": X3,
        "X1_mean": means[0],
        "X2_mean": means[1],
        "X3_mean": means[2],
        "zdata_mass_center": means,
    }


def get_orientation_tensor(X1_p,X2_p,X3_p):

    X1_p=numpy.array(X1_p,dtype=float)
    X2_p=numpy.array(X2_p,dtype=float)
    X3_p=numpy.array(X3_p,dtype=float)
    orient_tensor=[
        [numpy.sum(X1_p*X1_p),numpy.sum(X1_p*X2_p),numpy.sum(X1_p*X3_p)],
        [numpy.sum(X1_p*X2_p),numpy.sum(X2_p*X2_p),numpy.sum(X2_p*X3_p)],
        [numpy.sum(X1_p*X3_p),numpy.sum(X2_p*X3_p),numpy.sum(X3_p*X3_p)],
    ]
    tau,V=numpy.linalg.eigh(orient_tensor)
    return {"orient_tensor": orient_tensor,"tau": tau,"V": V}


def tauV(matrix):

    tau,V,trace=[],[],0.0
    raw_tau,raw_vectors=numpy.linalg.eigh(matrix)
    # Orientation tensors are positive semidefinite. Roundoff can give
    # rank-deficient tensors tiny negative eigenvalues.
    if not numpy.isfinite(raw_tau).all() or raw_tau[-1] <= 0:
        raise ValueError("No finite principal direction")
    if raw_tau[0] < -32*numpy.finfo(float).eps*raw_tau[-1]:
        raise ValueError("Invalid orientation tensor")
    raw_tau=numpy.maximum(raw_tau,0)
    vectors=numpy.transpose(raw_vectors)
    for value in raw_tau:
        trace += value
    if trace != 0:
        raw_tau=[val/trace for val in raw_tau]
    order=sorted(range(3),key=lambda idx: raw_tau[idx],reverse=True)
    for idx in order:
        tau.append(raw_tau[idx])
        V.append(vectors[idx])
    return tau,V


def get_PD_direction(X1_prime,X2_prime,X3_prime,principal_axis):

    n=len(X1_prime)-1
    reference=numpy.array([
        X1_prime[0]-X1_prime[n],
        X2_prime[0]-X2_prime[n],
        X3_prime[0]-X3_prime[n],
    ])
    dot=numpy.dot(principal_axis,reference)
    if numpy.arccos(numpy.clip(dot,-1.0,1.0)) > numpy.pi/2.0:
        principal_axis=-1.0*numpy.array(principal_axis)
    return principal_axis


def cart2dir(cartesian_vectors):

    cart=numpy.array(cartesian_vectors,dtype=float)
    rad=numpy.pi/180.0
    if len(cart.shape) > 1:
        Xs,Ys,Zs=cart[:,0],cart[:,1],cart[:,2]
    else:
        Xs,Ys,Zs=cart[0],cart[1],cart[2]
    Rs=numpy.sqrt(Xs ** 2+Ys ** 2+Zs ** 2)
    decs=(numpy.arctan2(Ys,Xs)/rad) % 360.0
    incs=numpy.arcsin(Zs/Rs)/rad
    return numpy.array([decs,incs,Rs]).transpose()


def get_dec_and_inc(zdata,temperatures,tmin,tmax,anchored=True):

    zdata_segment=get_zdata_segment(zdata,temperatures,tmin,tmax)
    data=get_cart_primes_and_means(zdata_segment,anchored)
    tensor=get_orientation_tensor(data["X1_prime"],data["X2_prime"],data["X3_prime"])
    tau,V=tauV(tensor["orient_tensor"])
    PCA_sigma=[
        numpy.sqrt(abs(tau[0])),
        numpy.sqrt(abs(tau[1])),
        numpy.sqrt(abs(tau[2])),
    ]
    principal_dir=get_PD_direction(
        data["X1_prime"],data["X2_prime"],data["X3_prime"],V[0]
    )
    dec_inc=cart2dir(principal_dir)
    return (
        dec_inc[0],
        dec_inc[1],
        principal_dir,
        tau,
        V,
        data["zdata_mass_center"],
        PCA_sigma,
    )


def compute_directional_statistics(zdata,temperatures,tmin,tmax):

    anc=get_dec_and_inc(zdata,temperatures,tmin,tmax,anchored=True)
    free=get_dec_and_inc(zdata,temperatures,tmin,tmax,anchored=False)
    return {
        "anchored": {
            "dec": anc[0],
            "inc": anc[1],
            "vector": anc[2],
            "tau": anc[3],
            "eigenvectors": anc[4],
            "mass_center": anc[5],
            "pca_sigma": anc[6],
        },
        "free": {
            "dec": free[0],
            "inc": free[1],
            "vector": free[2],
            "tau": free[3],
            "eigenvectors": free[4],
            "mass_center": free[5],
            "pca_sigma": free[6],
        },
    }


def _angle_between_vectors(v1,v2):

    v1=numpy.asarray(v1,dtype=float)
    v2=numpy.asarray(v2,dtype=float)
    numerator=numpy.dot(v1,v2)
    denom=numpy.linalg.norm(v1)*numpy.linalg.norm(v2)
    if denom == 0:
        raise ValueError("Cannot compute angle with zero-length vector")
    cosine=numpy.clip(numerator/denom,-1.0,1.0)
    return math.degrees(numpy.arccos(cosine))


def calculate_dang(zdata,temperatures,tmin,tmax):

    stats=compute_directional_statistics(zdata,temperatures,tmin,tmax)
    return _angle_between_vectors(
        stats["free"]["mass_center"],stats["free"]["vector"]
    )


def _mad_from_tau(tau):

    tau=numpy.asarray(tau,dtype=float)
    if tau.shape[0] != 3:
        raise ValueError("MAD requires exactly three eigenvalues")
    if tau[0] == 0:
        raise ValueError("Leading eigenvalue must be non-zero")
    return math.degrees(numpy.arctan(numpy.sqrt((tau[1]+tau[2])/tau[0])))


def calculate_mad(zdata,temperatures,tmin,tmax):

    stats=compute_directional_statistics(zdata,temperatures,tmin,tmax)
    return {
        "MAD_Anc": _mad_from_tau(stats["anchored"]["tau"]),
        "MAD_Free": _mad_from_tau(stats["free"]["tau"]),
    }



def perform_york_regression(x_segment,y_segment):
    try:
        with numpy.errstate(over="raise",invalid="raise",divide="raise"):
            result=_york_regression(x_segment,y_segment)
    except FloatingPointError as exc:
        raise ValueError("Numerically undefined York fit") from exc
    if not all(numpy.isfinite(value).all() for value in result.values()):
        raise ValueError("Non-finite York fit")
    return result


def _york_regression(x_segment,y_segment):

    if numpy.iscomplexobj(x_segment) or numpy.iscomplexobj(y_segment):
        raise ValueError("York regression requires real observations")
    x_segment=numpy.asarray(x_segment,dtype=float)
    y_segment=numpy.asarray(y_segment,dtype=float)
    if x_segment.ndim != 1 or x_segment.shape != y_segment.shape:
        raise ValueError("x_segment and y_segment must be the same length")
    if x_segment.size < 3:
        raise ValueError("Need at least three points for York regression")
    if not numpy.isfinite(x_segment).all() or not numpy.isfinite(y_segment).all():
        raise ValueError("York regression requires finite observations")
    if numpy.ptp(x_segment) == 0 or numpy.ptp(y_segment) == 0:
        raise ValueError("York regression requires variation on both axes")
    x_mean=numpy.mean(x_segment)
    y_mean=numpy.mean(y_segment)
    x_err=x_segment-x_mean
    y_err=y_segment-y_mean
    numerator=numpy.sum(x_err*y_err)
    denom=numpy.sum(x_err ** 2)
    if denom == 0:
        raise ValueError("All x values are identical; cannot fit slope")
    slope=numpy.sign(numerator)*numpy.std(y_segment,ddof=1)/numpy.std(
        x_segment,ddof=1
    )
    if slope == 0:
        raise ValueError("York slope is undefined for zero covariance")
    # Algebraically equivalent to the expanded York variance, without
    # subtracting nearly equal positive terms for a near-perfect fit.
    residual=y_err-slope*x_err
    sigma=numpy.sqrt(numpy.sum(residual**2)/((x_segment.size-2)*denom))
    y_int=y_mean-slope*x_mean
    x_tag=(y_segment-y_int)/slope
    y_tag=slope*x_segment+y_int
    x_prime=(x_segment+x_tag)/2.0
    y_prime=(y_segment+y_tag)/2.0
    delta_x_prime=abs(numpy.max(x_prime)-numpy.min(x_prime))
    delta_y_prime=abs(numpy.max(y_prime)-numpy.min(y_prime))
    x_int=-y_int/slope
    return {
        "slope": slope,
        "sigma": sigma,
        "beta": abs(sigma/slope),
        "x_mean": x_mean,
        "y_mean": y_mean,
        "y_int": y_int,
        "x_int": x_int,
        "x_tag": x_tag,
        "y_tag": y_tag,
        "x_prime": x_prime,
        "y_prime": y_prime,
        "delta_x_prime": delta_x_prime,
        "delta_y_prime": delta_y_prime,
        "n": x_segment.size,
    }


def calculate_b_percent(x_segment,y_segment):

    return perform_york_regression(x_segment,y_segment)["slope"]


def calculate_b_sigma(x_segment,y_segment):

    return perform_york_regression(x_segment,y_segment)["sigma"]


def calculate_beta(x_segment,y_segment):

    return perform_york_regression(x_segment,y_segment)["beta"]


DEFAULT_SCAT_BETA = 0.1


def scat_beta_from_rules(rules):
    """The tightest upper bound wins, even when it is looser than the default."""
    return min((value for field, op, value in rules
                if field == "beta" and op in ("<", "<=", "=") and value >= 0),
               default=DEFAULT_SCAT_BETA)


def _scat_box(slope,x_mean,y_mean,beta_threshold):
    slope_err_threshold=abs(slope)*beta_threshold
    slope1=slope+2*slope_err_threshold
    slope2=slope-2*slope_err_threshold
    line1_y_int=y_mean-slope1*x_mean
    line2_y_int=y_mean-slope2*x_mean
    line1_x_int=-line1_y_int/slope1
    line2_x_int=-line2_y_int/slope2
    low_points=[(0,line1_y_int),(line2_x_int,0)]
    high_points=[(0,line2_y_int),(line1_x_int,0)]
    low_slope=(low_points[0][1]-low_points[1][1])/(
        low_points[0][0]-low_points[1][0]
    )
    high_slope=(high_points[0][1]-high_points[1][1])/(
        high_points[0][0]-high_points[1][0]
    )

    def low_bound(x_value):
        return low_slope*x_value+low_points[0][1]

    def high_bound(x_value):
        return high_slope*x_value+high_points[0][1]

    return low_bound,high_bound,high_points[1][0],high_points[0][1]


def _point_in_scat_box(point,low_bound,high_bound,x_max,y_max):

    x_value,y_value=point
    if x_value < 0 or y_value < 0:
        return False
    if x_value > x_max or y_value > y_max:
        return False
    upper=high_bound(x_value)
    lower=low_bound(x_value)
    return lower <= y_value <= upper


def calculate_scat(x_points,y_points,other_points=None,beta_threshold=DEFAULT_SCAT_BETA):

    if beta_threshold == -999:
        beta_threshold=DEFAULT_SCAT_BETA
    # At 2β >= 1 one bounding line is horizontal or reverses slope.
    if not 0 <= beta_threshold < 0.5:
        return None
    if other_points is None:
        other_points=[]
    regression=perform_york_regression(x_points,y_points)
    low_bound,high_bound,x_max,y_max=_scat_box(
        regression["slope"],regression["x_mean"],regression["y_mean"],beta_threshold
    )
    combined=list(zip(x_points,y_points))+list(other_points)
    return all(
        _point_in_scat_box(point,low_bound,high_bound,x_max,y_max)
        for point in combined
    )


def compute_vds(zdata,start=0,end=None):

    vectors=numpy.asarray(zdata,dtype=float)
    if vectors.ndim != 2 or vectors.shape[1] != 3:
        raise ValueError("zdata must be an array of 3D vectors")
    if end is None or end > vectors.shape[0]:
        end=vectors.shape[0]
    diffs=[]
    for i in range(vectors.shape[0]-1):
        diffs.append(numpy.linalg.norm(vectors[i+1]-vectors[i]))
    diffs.append(numpy.linalg.norm(vectors[-1]))
    diffs=numpy.asarray(diffs)
    vds=numpy.sum(diffs)
    if not numpy.isfinite(vds) or vds == 0:
        raise ValueError("Vector difference sum is zero")
    segment=diffs[start:end]
    partial=numpy.sum(segment)
    if partial == 0:
        raise ValueError("Selected vector differences sum to zero")
    frac=partial/vds
    gap_max=numpy.max(segment)/partial
    return {
        "vector_diffs": diffs,
        "vds": vds,
        "vector_diffs_segment": segment,
        "partial_vds": partial,
        "FRAC": frac,
        "GAP_MAX": gap_max,
    }


def calculate_frac(zdata,start=0,end=None):

    return compute_vds(zdata,start,end)["FRAC"]


def calculate_gmax(zdata,start=0,end=None):

    return compute_vds(zdata,start,end)["GAP_MAX"]


# Screening uses full precision. Only round on explicit request.
def calculate_f(x_segment,y_segment,decimals=None):

    york=perform_york_regression(x_segment,y_segment)
    delta_y_prime=york["delta_y_prime"]
    y_int=york["y_int"]
    if y_int == 0:
        raise ValueError("Cannot compute f with zero Y-intercept")
    f_value=abs(delta_y_prime/abs(y_int))
    return f_value if decimals is None else round(f_value,decimals)


def calculate_fvds(x_segment,y_segment,zdata,start_index=0,end_index=None,decimals=None):

    york=perform_york_regression(x_segment,y_segment)
    delta_y_prime=york["delta_y_prime"]
    vds_data=compute_vds(zdata,start_index,end_index)
    f_vds=abs(delta_y_prime/vds_data["vds"])
    return f_vds if decimals is None else round(f_vds,decimals)


def _gap_factor(york_data):
    y_prime=york_data["y_prime"]
    delta_y_prime=york_data["delta_y_prime"]
    if delta_y_prime == 0:
        raise ValueError("Delta y′ is zero; cannot compute gap factor")
    if york_data["n"] < 2:
        raise ValueError("Need at least two points to compute g")
    diffs=numpy.diff(y_prime)
    numerator=numpy.sum(diffs ** 2)
    g_value=1.0-(numerator/(delta_y_prime ** 2))
    return g_value


def calculate_g(x_segment,y_segment,decimals=None):

    york=perform_york_regression(x_segment,y_segment)
    g_value=_gap_factor(york)
    return g_value if decimals is None else round(g_value,decimals)


def calculate_g_limit(n):

    if n <= 1:
        raise ValueError("n must be greater than 1 to compute g_lim")
    return (float(n)-2.0)/(float(n)-1.0)


def calculate_q(x_segment,y_segment,decimals=None):

    york=perform_york_regression(x_segment,y_segment)
    if york["sigma"] == 0:
        raise ValueError("Cannot compute q with zero slope uncertainty")
    if york["y_int"] == 0:
        raise ValueError("Cannot compute q with zero Y-intercept")
    f_value=abs(york["delta_y_prime"]/abs(york["y_int"]))
    g_value=_gap_factor(york)
    q_value=abs(york["slope"])*f_value*g_value/york["sigma"]
    return q_value if decimals is None else round(q_value,decimals)


def calculate_total_n(sequence):

    return len(sequence)


def calculate_nn(start_index,end_index):

    if end_index < start_index:
        raise ValueError("end_index must be >= start_index")
    return int(end_index-start_index+1)



def TaubinSVD(points):

    XY=numpy.array(points,dtype=float)
    X=XY[:,0]-numpy.mean(XY[:,0])
    Y=XY[:,1]-numpy.mean(XY[:,1])
    centroid=[numpy.mean(XY[:,0]),numpy.mean(XY[:,1])]
    Z=X*X+Y*Y
    Zmean=numpy.mean(Z)
    Z0=(Z-Zmean)/(2.0*numpy.sqrt(Zmean))
    ZXY=numpy.array([Z0,X,Y]).T
    _,_,V=numpy.linalg.svd(ZXY,full_matrices=False)
    V=V.transpose()
    A=V[:,2]
    A[0]=A[0]/(2.0*numpy.sqrt(Zmean))
    A=numpy.concatenate([A,[(-1.0*Zmean*A[0])]])
    a,b=(-1*A[1:3])/A[0]/2+centroid
    r=numpy.sqrt(A[1]*A[1]+A[2]*A[2]-4*A[0]*A[3])/abs(A[0])/2
    return a,b,r


def VarCircle(points,parameters):

    XY=numpy.array(points,dtype=float)
    n=len(XY)
    if n < 4:
        raise ValueError(
            "Circle cannot be calculated with less than 4 data points."
        )
    Dx=XY[:,0]-parameters[0]
    Dy=XY[:,1]-parameters[1]
    D=numpy.sqrt(Dx*Dx+Dy*Dy)-parameters[2]
    return numpy.dot(D,D)/(n-3)


def LMA(points,initial_parameters):

    factor_up=10.0
    factor_down=0.04
    lambda0=0.01
    epsilon=1e-6
    iter_max=50
    adjust_max=20
    Xshift=0
    Yshift=0
    dX=1
    dY=0
    n=len(points)
    anew=initial_parameters[0]+Xshift
    bnew=initial_parameters[1]+Yshift
    Anew=1.0/(2.0*initial_parameters[2])
    aabb=anew*anew+bnew*bnew
    Fnew=(aabb-initial_parameters[2]*initial_parameters[2])*Anew
    Tnew=numpy.arccos(-anew/numpy.sqrt(aabb))
    if bnew > 0:
        Tnew=2*numpy.pi-Tnew
    VarNew=VarCircle(points,initial_parameters)
    VarLambda=lambda0
    finish=0

    for _ in range(iter_max):
        Aold=Anew
        Fold=Fnew
        Told=Tnew
        VarOld=VarNew
        H=numpy.sqrt(1+4*Aold*Fold)
        aold=-H*numpy.cos(Told)/(Aold+Aold)-Xshift
        bold=-H*numpy.sin(Told)/(Aold+Aold)-Yshift
        Rold=1/abs(Aold+Aold)
        DD=1+4*Aold*Fold
        D=numpy.sqrt(DD)
        CT=numpy.cos(Told)
        ST=numpy.sin(Told)
        H11=H12=H13=H22=H23=H33=0
        F1=F2=F3=0

        for i in range(n):
            Xi=points[i][0]+Xshift
            Yi=points[i][1]+Yshift
            Zi=Xi*Xi+Yi*Yi
            Ui=Xi*CT+Yi*ST
            Vi=-Xi*ST+Yi*CT
            ADF=Aold*Zi+D*Ui+Fold
            SQ=numpy.sqrt(4*Aold*ADF+1)
            DEN=SQ+1
            Gi=2*ADF/DEN
            FACT=2/DEN*(1-Aold*Gi/SQ)
            DGDAi=FACT*(Zi+2*Fold*Ui/D)-Gi*Gi/SQ
            DGDFi=FACT*(2*Aold*Ui/D+1)
            DGDTi=FACT*D*Vi
            H11 += DGDAi*DGDAi
            H12 += DGDAi*DGDFi
            H13 += DGDAi*DGDTi
            H22 += DGDFi*DGDFi
            H23 += DGDFi*DGDTi
            H33 += DGDTi*DGDTi
            F1 += Gi*DGDAi
            F2 += Gi*DGDFi
            F3 += Gi*DGDTi

        for _ in range(1,adjust_max):
            G11=numpy.sqrt(H11+VarLambda)
            G12=H12/G11
            G13=H13/G11
            G22=numpy.sqrt(H22+VarLambda-G12*G12)
            G23=(H23-G12*G13)/G22
            G33=numpy.sqrt(H33+VarLambda-G13*G13-G23*G23)
            D1=F1/G11
            D2=(F2-G12*D1)/G22
            D3=(F3-G13*D1-G23*D2)/G33
            dT=D3/G33
            dF=(D2-G23*dT)/G22
            dA=(D1-G12*dF-G13*dT)/G11
            Anew=Aold-dA
            Fnew=Fold-dF
            Tnew=Told-dT
            if 1+4*Anew*Fnew < epsilon and VarLambda > 1:
                Xshift += dX
                Yshift += dY
                H=numpy.sqrt(1+4*Aold*Fold)
                aTemp=-H*numpy.cos(Told)/(Aold+Aold)+dX
                bTemp=-H*numpy.sin(Told)/(Aold+Aold)+dY
                rTemp=1/abs(Aold+Aold)
                Anew=1/(rTemp+rTemp)
                aabb=aTemp*aTemp+bTemp*bTemp
                Fnew=(aabb-rTemp*rTemp)*Anew
                Tnew=numpy.arccos(-aTemp/numpy.sqrt(aabb))
                if bTemp > 0:
                    Tnew=2*numpy.pi-Tnew
                VarNew=VarOld
                break
            if 1+4*Anew*Fnew < epsilon:
                VarLambda *= factor_up
                continue
            D=numpy.sqrt(1+4*Anew*Fnew)
            CT=numpy.cos(Tnew)
            ST=numpy.sin(Tnew)
            GG=0
            for i in range(n):
                Xi=points[i][0]+Xshift
                Yi=points[i][1]+Yshift
                Zi=Xi*Xi+Yi*Yi
                Ui=Xi*CT+Yi*ST
                ADF=Anew*Zi+D*Ui+Fnew
                SQ=numpy.sqrt(4*Anew*ADF+1)
                DEN=SQ+1
                Gi=2*ADF/DEN
                GG += Gi*Gi
            VarNew=GG/(n-3)
            H=numpy.sqrt(1+4*Anew*Fnew)
            anew=-H*numpy.cos(Tnew)/(Anew+Anew)-Xshift
            bnew=-H*numpy.sin(Tnew)/(Anew+Anew)-Yshift
            Rnew=1/abs(Anew+Anew)
            if VarNew <= VarOld:
                progress=(
                    abs(anew-aold)+abs(bnew-bold)+abs(Rnew-Rold)
                )/(Rnew+Rold)
                if progress < epsilon:
                    Aold=Anew
                    Fold=Fnew
                    Told=Tnew
                    VarOld=VarNew
                    finish=1
                    break
                VarLambda *= factor_down
                break
            VarLambda *= factor_up
        if finish == 1:
            break

    H=numpy.sqrt(1+4*Aold*Fold)
    result_a=-H*numpy.cos(Told)/(Aold+Aold)-Xshift
    result_b=-H*numpy.sin(Told)/(Aold+Aold)-Yshift
    result_r=1/abs(Aold+Aold)
    return result_a,result_b,result_r


def get_SSE(a,b,r,x_values,y_values):

    SSE=0.0
    X=numpy.array(x_values,dtype=float)
    Y=numpy.array(y_values,dtype=float)
    for x_val,y_val in zip(X,Y):
        SSE += (numpy.sqrt((x_val-a) ** 2+(y_val-b) ** 2)-r) ** 2
    return SSE


def AraiCurvature(x_values,y_values):

    X=numpy.array(list(map(float,x_values)))
    X=X/max(X)
    Y=numpy.array(list(map(float,y_values)))
    Y=Y/max(Y)
    XY=numpy.array(list(zip(X,Y)))
    initial=TaubinSVD(XY)
    best=LMA(XY,initial)
    best_a,best_b,best_r=best[0],best[1],best[2]
    if best_a <= numpy.mean(X) and best_b <= numpy.mean(Y):
        k=-1.0/best_r
    else:
        k=1.0/best_r
    SSE=get_SSE(best_a,best_b,best_r,X,Y)
    return k,best_a,best_b,SSE


def calculate_k(x_values,y_values):
  
    k_value,_,_,_=AraiCurvature(x_values,y_values)
    return k_value


def calculate_k_prime(x_segment,y_segment):

    x_segment=numpy.asarray(x_segment,dtype=float)
    y_segment=numpy.asarray(y_segment,dtype=float)
    if len(x_segment) < 4:
        raise ValueError("Need at least 4 points to calculate k_prime")
    k_value,_,_,_=AraiCurvature(x_segment,y_segment)
    return k_value


__all__=[
    "calculate_dang",
    "calculate_mad",
    "calculate_b_percent",
    "calculate_b_sigma",
    "calculate_beta",
    "calculate_scat",
    "calculate_frac",
    "calculate_gmax",
    "calculate_f",
    "calculate_fvds",
    "calculate_g",
    "calculate_g_limit",
    "calculate_q",
    "calculate_total_n",
    "calculate_nn",
    "calculate_k",
    "calculate_k_prime",
    "perform_york_regression",
    "compute_vds",
    "compute_directional_statistics",
]
