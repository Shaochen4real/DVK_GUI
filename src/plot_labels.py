"""Label placement for the Matplotlib specimen plots."""

import numpy as np

if __package__:
    from .numpy_utils import KDTree
else:
    from numpy_utils import KDTree


def _arange_multi(starts,stops):
    lengths = stops-starts
    if np.sum(lengths)==0:
        return np.array([],dtype=int)
    cat_start = np.repeat(starts,lengths)
    cat_counter = np.arange(lengths.sum())-np.repeat(lengths.cumsum()-lengths,lengths)
    return cat_start+cat_counter


def _overlap_intervals(starts1,ends1,starts2,ends2,closed=False):

    starts1 = np.asarray(starts1)
    ends1 = np.asarray(ends1)
    starts2 = np.asarray(starts2)
    ends2 = np.asarray(ends2)

    n1 = len(starts1)
    n2 = len(starts2)
    ids1 = np.arange(0,n1)
    ids2 = np.arange(0,n2)

    order1 = np.lexsort([ends1,starts1])
    order2 = np.lexsort([ends2,starts2])
    starts1,ends1,ids1 = starts1[order1],ends1[order1],ids1[order1]
    starts2,ends2,ids2 = starts2[order2],ends2[order2],ids2[order2]

    match_2in1_starts = np.searchsorted(starts2,starts1,"left")
    match_2in1_ends = np.searchsorted(starts2,ends1,"right" if closed else "left")
    match_1in2_starts = np.searchsorted(starts1,starts2,"right")
    match_1in2_ends = np.searchsorted(starts1,ends2,"right" if closed else "left")

    match_2in1_mask = match_2in1_ends > match_2in1_starts
    match_1in2_mask = match_1in2_ends > match_1in2_starts

    match_2in1_starts_f = match_2in1_starts[match_2in1_mask]
    match_2in1_ends_f = match_2in1_ends[match_2in1_mask]
    match_1in2_starts_f = match_1in2_starts[match_1in2_mask]
    match_1in2_ends_f = match_1in2_ends[match_1in2_mask]

    if len(match_2in1_starts_f) > 0:
        block1_col0 = np.repeat(ids1[match_2in1_mask],match_2in1_ends_f-match_2in1_starts_f)
        block1_col1 = ids2[_arange_multi(match_2in1_starts_f,match_2in1_ends_f)]
    else:
        block1_col0 = np.array([],dtype=int)
        block1_col1 = np.array([],dtype=int)

    if len(match_1in2_starts_f) > 0:
        block2_col0 = ids1[_arange_multi(match_1in2_starts_f,match_1in2_ends_f)]
        block2_col1 = np.repeat(ids2[match_1in2_mask],match_1in2_ends_f-match_1in2_starts_f)
    else:
        block2_col0 = np.array([],dtype=int)
        block2_col1 = np.array([],dtype=int)

    if len(block1_col0)==0 and len(block2_col0)==0:
        return np.empty((0,2),dtype=int)

    parts = []
    if len(block1_col0) > 0:
        parts.append(np.column_stack([block1_col0,block1_col1]))
    if len(block2_col0) > 0:
        parts.append(np.column_stack([block2_col0,block2_col1]))

    return np.vstack(parts) if parts else np.empty((0,2),dtype=int)


def _get_shifts_texts(coords):
    N = coords.shape[0]

    xoverlaps = _overlap_intervals(coords[:,0],coords[:,1],coords[:,0],coords[:,1])
    xoverlaps = xoverlaps[xoverlaps[:,0] != xoverlaps[:,1]]

    yoverlaps = _overlap_intervals(coords[:,2],coords[:,3],coords[:,2],coords[:,3])
    yoverlaps = yoverlaps[yoverlaps[:,0] != yoverlaps[:,1]]

    if len(xoverlaps)==0 or len(yoverlaps)==0:
        return np.zeros(N),np.zeros(N)

    xset = set(map(tuple,xoverlaps))
    yset = set(map(tuple,yoverlaps))
    overlaps_set = xset & yset

    if len(overlaps_set)==0:
        return np.zeros(N),np.zeros(N)

    overlaps = np.array(list(overlaps_set))

    diff = coords[overlaps[:,1]]-coords[overlaps[:,0]]

    xshifts_raw = np.where(np.abs(diff[:,0]) < np.abs(diff[:,1]),diff[:,0],diff[:,1])
    yshifts_raw = np.where(np.abs(diff[:,2]) < np.abs(diff[:,3]),diff[:,2],diff[:,3])

    xshifts = np.bincount(overlaps[:,0],xshifts_raw,minlength=N)
    yshifts = np.bincount(overlaps[:,0],yshifts_raw,minlength=N)

    return xshifts,yshifts


def _expand_coords(coords,x_frac,y_frac):
    mid_x = np.mean(coords[:,:2],axis=1)
    mid_y = np.mean(coords[:,2:],axis=1)
    x = np.subtract(coords[:,:2],mid_x[:,np.newaxis])*x_frac+mid_x[:,np.newaxis]
    y = np.subtract(coords[:,2:],mid_y[:,np.newaxis])*y_frac+mid_y[:,np.newaxis]
    return np.hstack([x,y])


def _random_shifts(coords,only_move="xy"):
    mids = np.hstack([
        np.mean(coords[:,:2],axis=1)[:,np.newaxis],
        np.mean(coords[:,2:],axis=1)[:,np.newaxis],
    ])

    unq,count = np.unique(mids,axis=0,return_counts=True)
    repeated_groups = unq[count > 1]

    for repeated_group in repeated_groups:
        repeated_idx = np.argwhere(np.all(mids==repeated_group,axis=1)).flatten()
        for idx in repeated_idx:
            shifts = (np.random.rand(2)-0.5)*2
            if "x" not in only_move:
                shifts[0] = 0
            elif "x+" in only_move:
                shifts[0] = np.abs(shifts[0])
            elif "x-" in only_move:
                shifts[0] = -np.abs(shifts[0])
            if "y" not in only_move:
                shifts[1] = 0
            elif "y+" in only_move:
                shifts[1] = np.abs(shifts[1])
            elif "y-" in only_move:
                shifts[1] = -np.abs(shifts[1])
            coords[idx] += np.asarray([shifts[0],shifts[0],shifts[1],shifts[1]])
    return coords


def _pull_back(coords,targets):
    dx = np.max(np.subtract(targets[:,0][:,np.newaxis],coords[:,:2]),axis=1)
    dy = np.max(np.subtract(targets[:,1][:,np.newaxis],coords[:,2:]),axis=1)
    return dx,dy


def _apply_shifts(coords,shifts_x,shifts_y):
    coords[:,:2] = np.subtract(coords[:,:2],shifts_x[:,np.newaxis])
    coords[:,2:] = np.subtract(coords[:,2:],shifts_y[:,np.newaxis])
    return coords


def _force_into_bbox(coords,bbox):
    xmin,xmax,ymin,ymax = bbox
    dx,dy = np.zeros(coords.shape[0]),np.zeros(coords.shape[0])
    dx[coords[:,0] < xmin] = (xmin-coords[:,0])[coords[:,0] < xmin]
    dx[coords[:,1] > xmax] = (xmax-coords[:,1])[coords[:,1] > xmax]
    dy[coords[:,2] < ymin] = (ymin-coords[:,2])[coords[:,2] < ymin]
    dy[coords[:,3] > ymax] = (ymax-coords[:,3])[coords[:,3] > ymax]
    return _apply_shifts(coords,-dx,-dy)


def _get_shifts_extra(coords,extra_coords):
    N = coords.shape[0]

    if extra_coords.shape[0]==0:
        return np.zeros(N),np.zeros(N)

    xoverlaps = _overlap_intervals(coords[:,0],coords[:,1],extra_coords[:,0],extra_coords[:,1])
    yoverlaps = _overlap_intervals(coords[:,2],coords[:,3],extra_coords[:,2],extra_coords[:,3])

    if len(xoverlaps)==0 or len(yoverlaps)==0:
        return np.zeros(N),np.zeros(N)

    xset = set(map(tuple,xoverlaps))
    yset = set(map(tuple,yoverlaps))
    overlaps_set = xset & yset

    if len(overlaps_set)==0:
        return np.zeros(N),np.zeros(N)

    overlaps = np.array(list(overlaps_set))

    diff_x = coords[overlaps[:,0],:2]-extra_coords[overlaps[:,1],:2][:,::-1]
    diff_y = coords[overlaps[:,0],2:]-extra_coords[overlaps[:,1],2:][:,::-1]

    xshifts_raw = np.where(np.abs(diff_x[:,0]) < np.abs(diff_x[:,1]),diff_x[:,0],diff_x[:,1])
    yshifts_raw = np.where(np.abs(diff_y[:,0]) < np.abs(diff_y[:,1]),diff_y[:,0],diff_y[:,1])

    xshifts = np.bincount(overlaps[:,0],xshifts_raw,minlength=N)
    yshifts = np.bincount(overlaps[:,0],yshifts_raw,minlength=N)

    return xshifts,yshifts


def _explode(coords,static_coords,max_move,r):
    N = coords.shape[0]
    x = coords[:,[0,1]].mean(axis=1)
    y = coords[:,[2,3]].mean(axis=1)
    points = np.vstack([x,y]).T

    if static_coords.shape[0] > 0:
        static_x = np.mean(static_coords[:,[0,1]],axis=1)
        static_y = np.mean(static_coords[:,[2,3]],axis=1)
        static_centers = np.vstack([static_x,static_y]).T
        points = np.vstack([points,static_centers])

    tree = KDTree(points)
    pairs = tree.query_pairs(r,output_type="ndarray")

    if len(pairs)==0:
        return np.zeros(N),np.zeros(N)

    pairs = pairs[pairs[:,0] < N]
    pairs = pairs[pairs[:,0] != pairs[:,1]]

    if len(pairs)==0:
        return np.zeros(N),np.zeros(N)

    diff = points[pairs[:,0]]-points[pairs[:,1]]
    xshifts = np.clip(np.bincount(pairs[:,0],diff[:,0],minlength=N),-max_move[0],max_move[0])
    yshifts = np.clip(np.bincount(pairs[:,0],diff[:,1],minlength=N),-max_move[1],max_move[1])

    return xshifts,yshifts


def _iterate(coords,target_coords,static_coords,force_text,force_static,
             force_pull,pull_threshold,expand,max_move,bbox_to_contain,only_move):
    coords = _random_shifts(coords,only_move.get("explode","xy"))

    text_shifts_x,text_shifts_y = _get_shifts_texts(_expand_coords(coords,expand[0],expand[1]))

    if static_coords.shape[0] > 0:
        static_shifts_x,static_shifts_y = _get_shifts_extra(
            _expand_coords(coords,expand[0],expand[1]),static_coords
        )
    else:
        static_shifts_x,static_shifts_y = np.zeros(coords.shape[0]),np.zeros(coords.shape[0])

    error_x = np.abs(text_shifts_x)+np.abs(static_shifts_x)
    error_y = np.abs(text_shifts_y)+np.abs(static_shifts_y)
    error = np.sum(np.append(error_x,error_y))

    pull_x,pull_y = _pull_back(coords,target_coords)
    pull_x[np.abs(pull_x) < pull_threshold] = 0
    pull_y[np.abs(pull_y) < pull_threshold] = 0

    text_shifts_x *= force_text[0]
    text_shifts_y *= force_text[1]
    static_shifts_x *= force_static[0]
    static_shifts_y *= force_static[1]
    pull_x *= -force_pull[0]
    pull_y *= -force_pull[1]
    pull_x[error_x != 0] = 0
    pull_y[error_y != 0] = 0

    if only_move:
        if "x" not in only_move.get("static","xy"):
            static_shifts_x = np.zeros_like(static_shifts_x)
        elif "x+" in only_move.get("static","xy"):
            static_shifts_x[static_shifts_x > 0] = 0
        elif "x-" in only_move.get("static","xy"):
            static_shifts_x[static_shifts_x < 0] = 0

        if "y" not in only_move.get("static","xy"):
            static_shifts_y = np.zeros_like(static_shifts_y)
        elif "y+" in only_move.get("static","xy"):
            static_shifts_y[static_shifts_y > 0] = 0
        elif "y-" in only_move.get("static","xy"):
            static_shifts_y[static_shifts_y < 0] = 0

    if only_move:
        if "x" not in only_move.get("text","xy"):
            text_shifts_x = np.zeros_like(text_shifts_x)
        elif "x+" in only_move.get("text","xy"):
            text_shifts_x[text_shifts_x > 0] = 0
        elif "x-" in only_move.get("text","xy"):
            text_shifts_x[text_shifts_x < 0] = 0

        if "y" not in only_move.get("text","xy"):
            text_shifts_y = np.zeros_like(text_shifts_y)
        elif "y+" in only_move.get("text","xy"):
            text_shifts_y[text_shifts_y > 0] = 0
        elif "y-" in only_move.get("text","xy"):
            text_shifts_y[text_shifts_y < 0] = 0

        if "x" not in only_move.get("pull","xy"):
            pull_x = np.zeros_like(pull_x)
        elif "x+" in only_move.get("pull","xy"):
            pull_x[pull_x > 0] = 0
        elif "x-" in only_move.get("pull","xy"):
            pull_x[pull_x < 0] = 0

        if "y" not in only_move.get("pull","xy"):
            pull_y = np.zeros_like(pull_y)
        elif "y+" in only_move.get("pull","xy"):
            pull_y[pull_y > 0] = 0
        elif "y-" in only_move.get("pull","xy"):
            pull_y[pull_y < 0] = 0

    shifts_x = text_shifts_x+static_shifts_x+pull_x
    shifts_y = text_shifts_y+static_shifts_y+pull_y

    shifts_x = np.clip(np.sign(shifts_x)*np.ceil(np.abs(shifts_x)),-max_move[0],max_move[0])
    shifts_y = np.clip(np.sign(shifts_y)*np.ceil(np.abs(shifts_y)),-max_move[1],max_move[1])

    coords = _apply_shifts(coords,shifts_x,shifts_y)

    if bbox_to_contain:
        coords = _force_into_bbox(coords,bbox_to_contain)

    return coords,error


def adjust_text(texts,x=None,y=None,ax=None,avoid_self=False,**kwargs):

    import matplotlib.pyplot as plt
    from timeit import default_timer as timer

    force_text = kwargs.get('force_text',(0.5,0.5))
    force_pull = kwargs.get('force_pull',(0.3,0.3))
    force_static = kwargs.get('force_static',(0.3,0.3))
    force_explode = kwargs.get('force_explode',(0.0,0.0))
    expand = kwargs.get('expand',(1.0,1.0))
    max_move = kwargs.get('max_move',(2,2))
    iter_lim = kwargs.get('iter_lim',30)
    time_lim = kwargs.get('time_lim',0.1)
    pull_threshold = kwargs.get('pull_threshold',0)
    explode_radius = kwargs.get('explode_radius',0)
    ensure_inside_axes = kwargs.get('ensure_inside_axes',True)
    only_move = kwargs.get('only_move',{"text": "xy","static": "xy","explode": "xy","pull": "xy"})

    if time_lim is None and iter_lim is None:
        time_lim = 0.1
        iter_lim = 30

    if isinstance(force_text,(int,float)):
        force_text = (force_text,force_text)
    if isinstance(force_pull,(int,float)):
        force_pull = (force_pull,force_pull)
    if isinstance(force_explode,(int,float)):
        force_explode = (force_explode,force_explode)
    if isinstance(max_move,(int,float)):
        max_move = (max_move,max_move)
    elif max_move is None:
        max_move = (np.inf,np.inf)

    if isinstance(only_move,str):
        only_move = {"text": only_move,"static": only_move,"explode": only_move,"pull": only_move}
    elif isinstance(only_move,dict):
        only_move.setdefault("text","xy")
        only_move.setdefault("static","xy")
        only_move.setdefault("explode","xy")
        only_move.setdefault("pull","xy")

    if not texts:
        return texts,[]

    if ax is None:
        ax = plt.gca()

    fig = ax.get_figure()

    try:
        fig.draw_without_rendering()
    except AttributeError:
        try:
            fig.canvas.draw()
        except Exception:
            pass

    try:
        transform = texts[0].get_transform()
    except IndexError:
        return texts,[]

    renderer = None
    if hasattr(fig.canvas,"get_renderer"):
        renderer = fig.canvas.get_renderer()
    elif hasattr(fig.canvas,"renderer"):
        renderer = fig.canvas.renderer

    if renderer is None:
        return texts,[]

    def get_2d_coords(texts_list):
        coords = []
        for text in texts_list:
            try:
                bbox = text.get_window_extent(renderer=renderer)
                coords.append([bbox.xmin,bbox.xmax,bbox.ymin,bbox.ymax])
            except Exception:
                coords.append([0,0,0,0])
        return np.array(coords,dtype=float)

    coords = get_2d_coords(texts)
    N = len(texts)

    original_coords = [text.get_unitless_position() for text in texts]
    original_coords_disp = transform.transform(original_coords)
    target_coords = original_coords_disp.copy()

    if x is not None and y is not None:
        x = np.asarray(x)
        y = np.asarray(y)
        point_coords = transform.transform(np.vstack([x,y]).T)
    else:
        point_coords = np.empty((0,2))

    if avoid_self:
        point_coords = np.vstack([point_coords,original_coords_disp]) if point_coords.shape[0] > 0 else original_coords_disp

    if point_coords.shape[0] > 0:
        point_size = 3
        static_coords = np.column_stack([
            point_coords[:,0]-point_size,
            point_coords[:,0]+point_size,
            point_coords[:,1]-point_size,
            point_coords[:,1]+point_size
        ])
    else:
        static_coords = np.empty((0,4))

    if explode_radius=="auto":
        explode_radius = max(
            (coords[:,1]-coords[:,0]).mean(),
            (coords[:,3]-coords[:,2]).mean()
        )

    if explode_radius > 0 and np.any(np.asarray(force_explode) > 0):
        explode_x,explode_y = _explode(coords,static_coords,max_move,explode_radius)

        if "x" not in only_move.get("explode","xy"):
            explode_x = np.zeros_like(explode_x)
        elif "x+" in only_move.get("explode","xy"):
            explode_x[explode_x < 0] = 0
        elif "x-" in only_move.get("explode","xy"):
            explode_x[explode_x > 0] = 0
        if "y" not in only_move.get("explode","xy"):
            explode_y = np.zeros_like(explode_y)
        elif "y+" in only_move.get("explode","xy"):
            explode_y[explode_y < 0] = 0
        elif "y-" in only_move.get("explode","xy"):
            explode_y[explode_y > 0] = 0

        coords = _apply_shifts(coords,-explode_x*force_explode[0],-explode_y*force_explode[1])

    if ensure_inside_axes:
        ax_bbox = ax.patch.get_extents()
        ax_bbox = (ax_bbox.xmin,ax_bbox.xmax,ax_bbox.ymin,ax_bbox.ymax)
    else:
        ax_bbox = False

    start_time = timer()
    step = 0
    error = np.inf

    while error > 0:
        coords,error = _iterate(
            coords,target_coords,static_coords,
            force_text=force_text,force_static=force_static,
            force_pull=force_pull,pull_threshold=pull_threshold,
            expand=expand,max_move=max_move,
            bbox_to_contain=ax_bbox,only_move=only_move
        )

        step += 1
        if time_lim is not None and timer()-start_time > time_lim:
            break
        if iter_lim is not None and step >= iter_lim:
            break

    for i,text in enumerate(texts):
        text_mid_x = (coords[i,0]+coords[i,1])/2
        text_mid_y = (coords[i,2]+coords[i,3])/2
        new_pos = transform.inverted().transform([[text_mid_x,text_mid_y]])[0]
        text.set_verticalalignment('center')
        text.set_horizontalalignment('center')
        text.set_position(new_pos)

    return texts,[]
