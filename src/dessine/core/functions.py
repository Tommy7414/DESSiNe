# Functions.py 

from brian2 import prefs
prefs.codegen.target = 'numpy'
import numpy as np 
import pickle 
import os 
import matplotlib.pyplot as plt 
import pandas as pd 
from brian2 import ms, Hz
import datetime
from dessine.core.network_set import build_network 
from dessine.core.validation_analysis import stimulus_amplitudes, detect_decision, metadata_signature

def DataGeneration( 
    params, 
    num_trial=100, 
    evidence_strength=0.0, 
    threshold=60.0,     # Decision threshold (Hz) consistent with GUI 
    trial_len=2000.0,   # Total stimulus duration per trial (ms) 
    BG_len=300.0,       # Background activity duration (ms) 
    input_amp=0.00156   # Sensory input amplitude (matches GUI default) 
): 
    """ 
    Generate multiple trials of data using the Brian2 network defined by build_network(params). 
    Parameters 
    ---------- 
    params : dict 
        Dictionary of network parameters (gamma_ee, gamma_ie, gamma_ei, gamma_ii, etc.) 
        as defined in 'Network_set.py'. 
    num_trial : int 
        Number of trials to run and generate. 
    evidence_strength : float
        Signed percentage in [-100, 100], not a fraction. E_R and E_L receive
        input_amp*(1+evidence_strength/100) and *(1-evidence_strength/100).
    threshold : float 
        Decision threshold in Hz. If E_L or E_R exceed this rate, the network is considered to have made a choice. 
    trial_len : float 
        Duration (in ms) of the stimulus phase per trial. 
    BG_len : float 
        Duration (in ms) of the background phase before stimulus onset. 
    input_amp : float 
        Nonnegative model-internal, dimensionless input amplitude (I : 1).
    Returns 
    ------- 
    Result_list : dict 
        Keys are trial indices (0..num_trial-1). Each value is either None (no decision) 
        or a list/tuple with structure: 
        [ER_flag, EL_flag, ER_RT, EL_RT, times, difference_ER_EL, rateER, rateEL, rateIL, rateIR] 
        where 'ER_flag' / 'EL_flag' are 0/1 indicating which side fired, 
        'ER_RT' / 'EL_RT' are absolute-ms crossing times frozen at the
        accepted online decision. The time grid, excitatory rates and their
        difference retain the accepted online prefix, including background.
        Inhibitory rates retain their final 30-ms smoothing context but are
        truncated to this same time grid. The later 150-ms stimulus extension
        and 200-ms post-stimulus period are simulated but not saved here.
        Smoothing sigma is 10 ms for excitation and 30 ms for inhibition.
    total_EL_RT : list of floats 
        Reaction times for E_L decisions across all trials. 
    total_ER_RT : list of floats 
        Reaction times for E_R decisions across all trials. 
    NO_decision : np.ndarray of int (0 or 1) 
        1 if no decision was made for that trial, 0 otherwise. 
    EL_firing : np.ndarray of int (0 or 1) 
        1 if E_L reached threshold unambiguously in that trial, 0 otherwise. 
    ER_firing : np.ndarray of int (0 or 1) 
        1 if E_R reached threshold unambiguously in that trial, 0 otherwise. 
    """ 
    # 1) Build the network (make sure build_network is actually imported from Network_set) 
    net, eqs, neuron_groups, synapses, monitors = build_network(params) 
    # 2) Store the initial state for later resetting 
    net.store('default') 
    # 3) Create containers for results 
    total_EL_RT = [] 
    total_ER_RT = [] 
    NO_decision = np.zeros(num_trial, dtype=int) 
    EL_firing   = np.zeros(num_trial, dtype=int) 
    ER_firing   = np.zeros(num_trial, dtype=int) 
    Result_list = {} 
    EL_RT = None 
    ER_RT = None 
    # Define a "low threshold" (for partial checks) 
    low_threshold = threshold * 0.5 
    # Loop over trials 
    for k in range(num_trial): 
        net.restore('default') 
        # run background activity 
        neuron_groups['E_L'].I   = 0 
        neuron_groups['E_R'].I   = 0 
        neuron_groups['NSE'].I   = 0 
        neuron_groups['Inh_L'].I = 0 
        neuron_groups['Inh_R'].I = 0 
        net.run(BG_len * ms) 
        # sensory input 
        E_R_input, E_L_input = stimulus_amplitudes(input_amp, evidence_strength)
        neuron_groups['E_R'].I = E_R_input 
        neuron_groups['E_L'].I = E_L_input 
        # trial phase 
        stim_elapsed = 0*ms 
        decision_made = False 
        chunk = 10*ms 
        while stim_elapsed < trial_len*ms and not decision_made: 
            remaining = trial_len*ms - stim_elapsed 
            this_step = chunk if remaining > chunk else remaining 
            net.run(this_step) 
            stim_elapsed += this_step 
            rateEL = monitors['rate_EL'].smooth_rate(width=10*ms)/Hz 
            rateER = monitors['rate_ER'].smooth_rate(width=10*ms)/Hz 
            times  = monitors['rate_EL'].t / ms 
            eligible = times >= BG_len - 1e-7
            idx_high_EL = np.where(eligible & (rateEL >= threshold))[0]
            idx_high_ER = np.where(eligible & (rateER >= threshold))[0]
            idx_low_EL  = np.where(eligible & (rateEL >= low_threshold))[0]
            idx_low_ER  = np.where(eligible & (rateER >= low_threshold))[0]
            decision = detect_decision(times, rateER, rateEL, threshold, BG_len)
            # Keep the legacy post-threshold simulation protocol.
            if decision['choice'] != 0:
                # Freeze the online crossing before adding future samples.
                decision_time = float(decision['time_absolute_ms'])
                net.run(150 * ms) 
                # --- for E_R win clearly --- 
                if decision['choice'] == 1:
                    neuron_groups['E_L'].I   = 0 
                    neuron_groups['E_R'].I   = 0 
                    net.run(200 * ms) 
                     
                    ER_RT = decision_time
                    ER_firing[k] = 1 
                    total_ER_RT.append(ER_RT) 
                    # Preserve the original E prefix and final-smoothed I values.
                    rateIL = (monitors['rate_IL'].smooth_rate(width=30*ms)/Hz)[:len(times)]
                    rateIR = (monitors['rate_IR'].smooth_rate(width=30*ms)/Hz)[:len(times)]
                    difference_ER_EL = rateER - rateEL 
                    Result_list[k] = [ 
                        1, 0, ER_RT, None, 
                        list(times), 
                        list(difference_ER_EL), 
                        list(rateER), 
                        list(rateEL), 
                        list(rateIL),
                        list(rateIR)
                    ] 
                    decision_made = True 
                # --- for E_L win clearly -- 
                elif decision['choice'] == -1:
                    neuron_groups['E_L'].I   = 0 
                    neuron_groups['E_R'].I   = 0 
                    net.run(200 * ms) 
                     
                    EL_RT = decision_time
                    EL_firing[k] = 1 
                    total_EL_RT.append(EL_RT) 
                    # Preserve the original E prefix and final-smoothed I values.
                    rateIL = (monitors['rate_IL'].smooth_rate(width=30*ms)/Hz)[:len(times)]
                    rateIR = (monitors['rate_IR'].smooth_rate(width=30*ms)/Hz)[:len(times)]
                    difference_ER_EL = rateER - rateEL 
                    Result_list[k] = [ 
                        0, 1, None, EL_RT, 
                        list(times), 
                        list(difference_ER_EL), 
                        list(rateER), 
                        list(rateEL), 
                        list(rateIL),
                        list(rateIR)
                    ] 
                    decision_made = True 
                else: 
                    pass 
        if not decision_made: 
            NO_decision[k] = 1 
            Result_list[k] = None 
            ER_RT = None 
            EL_RT = None 
        print(f"Trial {k+1}/{num_trial}: EL_firing={EL_firing[k]}, " 
            f"ER_firing={ER_firing[k]}, NO_decision={NO_decision[k]}, Trial_RT={EL_RT if EL_firing[k] else ER_RT}") 
    # Return all results 
    return Result_list, total_EL_RT, total_ER_RT, NO_decision, EL_firing, ER_firing 

def save_result_with_metadata(
    file_path,
    params,
    evidence_strength,
    num_trial,
    threshold,
    trial_len,
    BG_len,
    input_amp,
    result_list
):
    """
    Save schema-v2 metadata and trials to a GUI-readable pickle file.

    ``file_path`` is a str/path-like file in an existing directory; an existing
    file is overwritten. ``params`` is the dictionary from init_parameters.
    ``evidence_strength`` is signed percent, ``threshold`` is Hz, and
    ``trial_len``/``BG_len`` are ms. ``input_amp`` is dimensionless.
    ``num_trial`` describes this batch; pass its actual requested count.
    ``result_list`` is the trial dictionary returned by DataGeneration, including
    None timeouts. No simulation or structural validation is performed.

    Returns None. Saving a GUI-compatible structure does not make the core and
    GUI simulation protocols identical; generator/protocol/source provenance is
    recorded explicitly. See docs/data_format.md for fields and time origins.
    """
    meta = {
        "gamma_ee": params.get('gamma_ee', 0.0),
        "gamma_ei": params.get('gamma_ei', 0.0),
        "gamma_ie": params.get('gamma_ie', 0.0),
        "gamma_ii": params.get('gamma_ii', 0.0),
        "evidence_strength": evidence_strength,
        "num_trial": num_trial,
        "threshold": threshold,
        "trial_len": trial_len,
        "BG_len": BG_len,
        "input_amp": input_amp,
        "timestamp": datetime.datetime.now().isoformat(),
        "top_down": params.get('top_down', False) 
    }

    if meta["top_down"]:
        meta['S'] = params.get('S')
        meta['R'] = params.get('R')

    data_to_save = {
        "metadata": meta,
        "result_list": result_list
    }

    from dessine.validation.data_io import protocol_metadata
    meta.update(protocol_metadata(params))

    with open(file_path, 'wb') as f:
        pickle.dump(data_to_save, f)

    print(f"[save_result_with_metadata] Save done: {file_path}") 

def run_experiment(
    params,
    evidence_strength_list=[0, 3.2, 6.4, 12.8, 25.6, 51.2],
    evidence_strength_index=1,
    num_trial=50,
    threshold=40,
    trial_len=2000,
    BG_len=300,
    input_amp=0.00156,
    trial_n='0'
):
    """
    Run DataGeneration for one strength from the list and save a single .pkl with metadata.
    """
    evidence_strength = evidence_strength_list[evidence_strength_index]

    (Result_list, total_EL_RT, total_ER_RT, NO_decision, EL_firing, ER_firing) = DataGeneration(
        params=params, num_trial=num_trial, evidence_strength=evidence_strength, threshold=threshold,
        trial_len=trial_len, BG_len=BG_len, input_amp=input_amp
    )

    # 1. 建立 metadata
    meta = {
        "gamma_ee":          params.get('gamma_ee', 0.0),
        "gamma_ei":          params.get('gamma_ei', 0.0),
        "gamma_ie":          params.get('gamma_ie', 0.0),
        "gamma_ii":          params.get('gamma_ii', 0.0),
        "evidence_strength": evidence_strength,
        "num_trial":         num_trial,
        "threshold":         threshold,
        "trial_len":         trial_len,
        "BG_len":            BG_len,
        "input_amp":         input_amp,
        "timestamp":         datetime.datetime.now().isoformat(),
        "top_down":          params.get('top_down', False)
    }
    from dessine.validation.data_io import protocol_metadata
    meta.update(protocol_metadata(params))
    filename_base = f"EE{meta['gamma_ee']}_EI{meta['gamma_ei']}_IE{meta['gamma_ie']}_II{meta['gamma_ii']}"
    
    if meta["top_down"]:
        meta['S'] = params.get('S')
        meta['R'] = params.get('R')
        filename_base += f"_S{meta['S']}_R{meta['R']}"

    folder_name = "data"
    if not os.path.exists(folder_name):
        os.makedirs(folder_name)
    
    filename = os.path.join(
        folder_name,
        f"{filename_base}_strength{evidence_strength}_trialCount{num_trial}_trialN{trial_n}.pkl"
    )
    data_to_save = {
        "metadata": meta,
        "result_list": Result_list
    }

    with open(filename, 'wb') as f:
        pickle.dump(data_to_save, f)

    print(f"Saved data with metadata to {filename}")
    return (Result_list, total_EL_RT, total_ER_RT, NO_decision, EL_firing, ER_firing)

def load_and_merge_data_with_metadata(file_paths, initial_offset=0, step=100):
    """
    Load trusted pickle files and merge only matching simulation metadata.

    ``file_paths`` is a nonempty sequence of str/path-like files. Matching uses
    metadata_signature, including evidence percent, model/population settings,
    protocol, smoothing and source hashes. Missing legacy fields remain UNKNOWN;
    every file must supply evidence_strength. Incompatible files raise ValueError.

    Returns (merged_trials, first_file_metadata). Keys are reindexed to prevent
    collisions, starting at ``initial_offset`` and advancing by at least ``step``.
    The returned metadata is not aggregated: use len(merged_trials) for its count.
    Across-strength curves group separately; never merge different strengths as
    one trial pool. Missing historical settings cannot establish equivalence.
    """
    if not file_paths:
        raise ValueError("No file paths given.")

    merged_dict = {}
    key_offset = initial_offset
    base_metadata = None

    for i, path in enumerate(file_paths):
        with open(path, 'rb') as f:
            loaded_data = pickle.load(f)

        if "metadata" not in loaded_data or "result_list" not in loaded_data:
            raise ValueError(f"File {path} does not contain 'metadata' or 'result_list'")

        meta = loaded_data["metadata"]
        res  = loaded_data["result_list"]

        # ---- strict requirement: must have evidence_strength (no downward compatibility) ----
        if "evidence_strength" not in meta:
            raise ValueError(f"File {path} metadata missing required key: 'evidence_strength'")

        if base_metadata is None:
            base_metadata = meta
            # also enforce base has evidence_strength
            if "evidence_strength" not in base_metadata:
                raise ValueError(f"Base file {path} metadata missing required key: 'evidence_strength'")
        else:
            base_td = base_metadata.get('top_down', False)
            meta_td = meta.get('top_down', False)

            error_msg = ""
            # FIX: compare evidence_strength, not "strength"
            if metadata_signature(base_metadata) != metadata_signature(meta):
                error_msg = "Simulation metadata mismatch"
            elif base_td != meta_td:
                error_msg = "top_down flag mismatch"
            elif base_td and (base_metadata.get('S') != meta.get('S') or base_metadata.get('R') != meta.get('R')):
                error_msg = "S or R values mismatch"

            if error_msg:
                raise ValueError(
                    f"Metadata mismatch in file {path}: {error_msg}.\n"
                    f"Base: {base_metadata}\n"
                    f"Current: {meta}"
                )

        # Merge data
        shifted = {(key_offset + j): v for j, v in enumerate(res.values())}
        merged_dict.update(shifted)
        key_offset += max(step, len(res))

    return merged_dict, base_metadata

def _strength_to_log10(strength_list, zero_replacement=1e-3):
    """
    Convert strength (%) to log10(x) for plotting.
    - x==0 -> zero_replacement (avoid log10(0))
    Return: x_log10, x_safe
    """
    x = np.asarray(strength_list, dtype=float)
    if np.any(x < 0):
        raise ValueError(f"evidence_strength contains negative values: {x[x < 0]}")
    x_safe = np.where(x == 0, float(zero_replacement), x)
    x_log10 = np.log10(x_safe)
    return x_log10, x_safe

def _apply_log10_ticks_from_strengths(ax, strength_list, zero_replacement=1e-3):
    """
    Put xticks at log10(strength), but label them using original strength values.
    Ensures 0 is shown as '0' on axis (mapped to log10(zero_replacement)).
    """
    xs = np.asarray(strength_list, dtype=float)

    # unique sorted ticks
    ticks = np.unique(xs)
    ticks_safe = np.where(ticks == 0, float(zero_replacement), ticks)
    ax.set_xticks(np.log10(ticks_safe))

    def _fmt(v):
        if abs(v) < 1e-12:
            return "0"
        # keep 3.2 / 12.8 etc
        s = f"{v:.6g}"
        return s

    ax.set_xticklabels([_fmt(v) for v in ticks])

def _fit_psychometric_logistic_log10(x, y, n_alpha=200, n_beta=200):
    """
    Fit y ~ A + (B-A) * sigmoid((log10(x) - alpha)/beta)
    Return (A, B, alpha, beta)
    """
    x = np.asarray(x, float)
    y = np.asarray(y, float)

    # avoid log issues
    x = np.clip(x, 1e-6, None)
    logx = np.log10(x)

    # search ranges (夠用、穩定，不會太慢)
    a_min, a_max = float(logx.min()) - 0.5, float(logx.max()) + 0.5
    b_min, b_max = 0.05, 1.5

    alphas = np.linspace(a_min, a_max, n_alpha)
    betas  = np.linspace(b_min, b_max, n_beta)

    best = None
    best_sse = np.inf

    # grid search alpha,beta; given them, A,C are linear => least squares
    for alpha in alphas:
        # vectorize beta loop a bit
        for beta in betas:
            f = 1.0 / (1.0 + np.exp(-(logx - alpha) / beta))  # sigmoid

            # y = A + C*f ; solve A,C via least squares
            X = np.column_stack([np.ones_like(f), f])
            A, C = np.linalg.lstsq(X, y, rcond=None)[0]
            B = A + C

            # optional: clamp to [0,1] if you want nice psychometric bounds
            A2 = np.clip(A, 0.0, 1.0)
            B2 = np.clip(B, 0.0, 1.0)
            C2 = B2 - A2

            yhat = A2 + C2 * f
            sse = float(np.sum((y - yhat) ** 2))

            if sse < best_sse:
                best_sse = sse
                best = (A2, B2, float(alpha), float(beta))

    return best  # (A, B, alpha, beta)

def _psychometric_curve(x, A, B, alpha, beta):
    x = np.asarray(x, float)
    x = np.clip(x, 1e-6, None)
    logx = np.log10(x)
    f = 1.0 / (1.0 + np.exp(-(logx - alpha) / beta))
    return A + (B - A) * f

def calculate_behavior_summary(result_list, BG_len=0.0, trial_len=2000.0, strength=0.):
    """P(right | decision), mean/SD of BOTH decision sides, in stimulus ms.

    Legacy tuples store absolute-ms crossings. Pass the file's BG_len for
    stimulus-relative results. Undefined quantities remain None, never zero.
    """
    from dessine.core.validation_analysis import summarize_records
    records = []
    for trial in result_list.values():
        if trial is None:
            records.append(dict(choice=0, rt_ms=None))
            continue
        right, left = trial[:2]
        choice = 1 if (right, left) == (1, 0) else -1 if (right, left) == (0, 1) else 0
        value = trial[2] if choice == 1 else trial[3] if choice == -1 else None
        records.append(dict(choice=choice, rt_ms=None if value is None else float(value)-BG_len))
    summary = summarize_records(records, strength=strength, deadline_ms=trial_len)
    # Nominal 95% Wilson score interval conditional on a valid decision.
    n, k = summary['n_decided'], summary['n_right']
    lower = upper = None
    if n:
        z = 1.959963984540054
        p = k/n
        denominator = 1 + z*z/n
        center = (p + z*z/(2*n))/denominator
        radius = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))/denominator
        lower, upper = max(0., center-radius), min(1., center+radius)
    summary.update(p_right_wilson_lower=lower, p_right_wilson_upper=upper)
    return summary


def calculate_performance(result_list, BG_len=0.0, trial_len=2000.0):
    """P(right | decision), both-side stimulus-relative RT mean and SD.

    Undefined cells remain None. See calculate_behavior_summary for counts and
    the nominal 95% Wilson interval used by the behavioral comparison plot.
    """
    summary = calculate_behavior_summary(result_list, BG_len, trial_len)
    return (summary['p_right_given_decision'], summary['mean_decision_ms'], summary['std_decision_ms'])

def calculate_fail_rate(result_list): 
    """ 
    Fraction of trials for which 'trial is None' (i.e., no decision). 
    """ 
    total = len(result_list) 
    if total == 0: 
        return None 
    no_decisions = sum(trial is None for trial in result_list.values()) 
    return no_decisions / total 

def plot_performance_and_rt(
    strength_list,
    results_polA,
    results_polB,
    labelA="Pol0",
    labelB="Pol2"
):
    perfA, rtA, rtStdA = [], [], []
    perfB, rtB, rtStdB = [], [], []

    for ss in strength_list:
        strength_key = f"strength{ss}"
        if strength_key in results_polA:
            pA = results_polA[strength_key]["Performance"]
            rA = results_polA[strength_key]["Avg_ER_Reaction_Time"]
            rsA= results_polA[strength_key]["Std_ER_Reaction_Time"]
        else:
            pA, rA, rsA = None, None, None
        perfA.append(pA); rtA.append(rA); rtStdA.append(rsA)

        if strength_key in results_polB:
            pB = results_polB[strength_key]["Performance"]
            rB = results_polB[strength_key]["Avg_ER_Reaction_Time"]
            rsB= results_polB[strength_key]["Std_ER_Reaction_Time"]
        else:
            pB, rB, rsB = None, None, None
        perfB.append(pB); rtB.append(rB); rtStdB.append(rsB)

    perfA = np.array([p if p is not None else np.nan for p in perfA])
    rtA   = np.array([r if r is not None else np.nan for r in rtA])
    rtStdA= np.array([s if s is not None else np.nan for s in rtStdA])
    perfB = np.array([p if p is not None else np.nan for p in perfB])
    rtB   = np.array([r if r is not None else np.nan for r in rtB])
    rtStdB= np.array([s if s is not None else np.nan for s in rtStdB])

    # --- x transform ---
    x_log10, _ = _strength_to_log10(strength_list, zero_replacement=1e-3)

    # Psychometric curve
    plt.figure(figsize=(10, 5))
    plt.plot(x_log10, perfA, 'o-', label=labelA)
    plt.plot(x_log10, perfB, 'o-', label=labelB)
    plt.title("Psychometric Curve (Performance vs. Evidence Strength)")
    plt.xlabel("Evidence Strength (%)")
    plt.ylabel("Performance (fraction of E_R decisions)")
    plt.grid(True)
    _apply_log10_ticks_from_strengths(plt.gca(), strength_list, zero_replacement=1e-3)
    plt.legend()
    plt.show()

    # Reaction time with error bars
    plt.figure(figsize=(10, 5))
    plt.errorbar(x_log10, rtA, yerr=rtStdA, fmt='o-', capsize=5, label=labelA)
    plt.errorbar(x_log10, rtB, yerr=rtStdB, fmt='o-', capsize=5, label=labelB)
    plt.title("Reaction Time vs. Evidence Strength")
    plt.xlabel("Evidence Strength (%)")
    plt.ylabel("Reaction Time (ms)")
    plt.grid(True)
    _apply_log10_ticks_from_strengths(plt.gca(), strength_list, zero_replacement=1e-3)
    plt.legend()
    plt.show()

def compute_non_regret_performance(result_list, bm): 
    """ 
    Compute a Non-Regret performance array over a range of benchmarks (bm). 
    For each trial, check difference_array=trial[5]. If difference_array[i]>bm => E_R "triggered". 
    If E_R side actually fired => it's a non-regret success. 
    """ 
    import numpy as np 
    NR_performance = [] 
    for threshold_bm in bm: 
        ER_NR = 0 
        ER_total = 0 
        for trial in result_list.values(): 
            if trial is not None: 
                difference_array = trial[5] 
                ER_flag = trial[0]  # 1 if E_R fired 
                for val in difference_array: 
                    if val > threshold_bm: 
                        ER_total += 1 
                        if ER_flag == 1: 
                            ER_NR += 1 
                        break 
        if ER_total > 0: 
            NR_performance.append(ER_NR / ER_total) 
        else: 
            NR_performance.append(np.nan) 
    return NR_performance 

def plot_non_regret(bm, NR_results_dict, labels_dict, title="Non-Regret Performance"): 
    """ 
    Plot Non-Regret performance vs. benchmark for multiple conditions. 
    """ 
    plt.figure(figsize=(10, 5)) 
    for key, NR_data in NR_results_dict.items(): 
        label = labels_dict.get(key, key) 
        plt.plot(bm, NR_data, marker='o', linestyle='-', label=label) 
    plt.title(title) 
    plt.xlabel("Benchmark") 
    plt.ylabel("Non-Regret Performance") 
    plt.grid(True) 
    plt.legend() 
    plt.show() 

def full_analysis_pipeline(file_paths_dict, benchmark_array): 
    """ 
    Merge data from multiple .pkl files (grouped by evidence strength), then compute performance,  
    reaction times, fail rates, and non-regret metrics for each evidence strength. 
    """ 
    all_merged_results = {} 
    offset = 0
    metadata_by_strength = {}
    for strength, paths in file_paths_dict.items(): 
        merged_dict, meta = load_and_merge_data_with_metadata(paths, initial_offset=offset, step=100)
        offset += len(merged_dict)
        all_merged_results[f"strength{strength}"] = merged_dict 
        metadata_by_strength[f"strength{strength}"] = meta
    perf_dict = {} 
    non_regret_dict = {} 
    for strength, merged_dict in all_merged_results.items(): 
        perf, rt_mean, rt_std = calculate_performance(merged_dict, BG_len=metadata_by_strength[strength].get('BG_len',0), trial_len=metadata_by_strength[strength].get('trial_len',2000))
        fail_rate = calculate_fail_rate(merged_dict) 
        perf_dict[strength] = { 
            "Performance": perf, 
            "Mean_Decision_Time": rt_mean,
            "Avg_ER_Reaction_Time": rt_mean,  # deprecated compatibility alias; both sides
            "Std_ER_Reaction_Time": rt_std, 
            "Fail_Rate": fail_rate 
        } 
        # Non-Regret 
        nr_data = compute_non_regret_performance(merged_dict, benchmark_array) 
        non_regret_dict[strength] = nr_data 
    return all_merged_results, perf_dict, non_regret_dict 

def plot_energy_landscapes(Result_list, time_window, plot_full_scale=False,
                           EXC=True, lim=40, color=None, label=None, delta_ms=20.,
                           metadata=None, alignment='decision', bin_width=.1,
                           min_trials=1, stop_at_decision=False):
    """Script adapter for the same estimator used by the GUI and QC tests."""
    fig, ax = plt.subplots(figsize=(10, 6))
    plot_energy_landscapes_on_figure(Result_list, fig, ax, time_window,
        plot_full_scale, EXC, lim, color, label, delta_ms=delta_ms, metadata=metadata,
        alignment=alignment, bin_width=bin_width, min_trials=min_trials,
        stop_at_decision=stop_at_decision)
    fig.tight_layout()
    plt.show()


def plot_energy_landscapes_on_figure(Result_list, fig, ax, time_window, plot_full_scale,
        EXC=True, lim=40, color=None, label=None, reset_ax=True, boundary_value=None,
        delta_ms=20., metadata=None, alignment='decision', bin_width=.1, min_trials=1,
        stop_at_decision=False):
    """Finite-lag drift integration; unsupported RT windows are skipped explicitly.

    Legacy RT is ABSOLUTE milliseconds. It is never guessed/scaled. Provide
    metadata for stimulus origin; without it, full-scale uses absolute time.
    U(0)=0 for every curve, including a restricted state domain.
    """
    from dessine.validation.data_io import legacy_record
    from dessine.core.validation_analysis import drift_statistics
    import warnings
    if reset_ax:
        ax.clear()
    if not Result_list:
        raise ValueError('Result_list cannot be empty')
    meta = metadata or dict(BG_len=0, threshold=60, trial_len=1e12)
    records = [legacy_record(td, meta) for td in Result_list.values()]
    if not EXC:
        for rec in records:
            if rec['t_ms'] is not None:
                rec['delta'] = rec['rate_ir'] - rec['rate_il']
    bound = min(lim, abs(boundary_value)) if boundary_value else lim
    requests = [(None, 'Full scale U(x)', '--')] if plot_full_scale else []
    requests += [(window, f'U(x): {window[0]}–{window[1]} ms from {alignment}', '-') for window in time_window]
    for window, default_label, style in requests:
        stats = drift_statistics(records, lag_ms=delta_ms, bin_width=bin_width,
            bounds=(-bound, bound), window_ms=window,
            alignment=alignment if window else 'stimulus', min_trials=min_trials,
            stop_at_decision=stop_at_decision)
        if not np.isfinite(stats['potential']).any():
            warnings.warn(f'No supported landscape for {default_label}; no fallback window was substituted', RuntimeWarning)
            continue
        kw = dict(linestyle=style, label=label or default_label)
        if color is not None: kw['color'] = color
        ax.plot(stats['x'], stats['potential'], **kw)
    ax.set_xlabel('ΔE rate (Hz)' if EXC else 'ΔI rate (Hz)')
    ax.set_xlim(-bound, bound)
    ax.set_ylabel('Effective potential (Hz²/ms); U(0)=0')
    ax.set_title('Energy Landscapes')
    ax.grid(True)
    if ax.lines: ax.legend(frameon=False)

def plot_behavioral_summary_on_figure(strength_list, groups, fig=None, axes=None):
    """Draw raw choice probabilities and both-side stimulus-relative RTs.

    Each group supplies ``summaries`` from calculate_behavior_summary, or legacy
    ``perf``, ``rt_mean``, ``rt_std`` arrays. Only summaries provide binomial
    counts and therefore Wilson 95% intervals; none are inferred from fractions.
    The two shared-x panels show zero evidence explicitly and never fit a curve.
    """
    from matplotlib.ticker import NullLocator
    if fig is None:
        fig = plt.figure(figsize=(6.5, 5.))
    if axes is None:
        ax, ax_rt = fig.subplots(2, 1, sharex=True)
    else:
        ax, ax_rt = axes
    x = np.asarray(strength_list, dtype=float)
    if x.ndim != 1 or not x.size or not np.isfinite(x).all():
        raise ValueError('Expected a nonempty finite evidence-strength vector')
    any_choice = any_rt = False
    for i, group in enumerate(groups):
        summaries = group.get('summaries')
        if summaries is not None:
            perf, rt_mean, rt_std, low, high = (
                np.asarray([r[key] for r in summaries], dtype=float)
                for key in ['p_right_given_decision', 'mean_decision_ms',
                            'std_decision_ms', 'p_right_wilson_lower',
                            'p_right_wilson_upper'])
        else:
            perf, rt_mean, rt_std = (np.asarray(group[key], dtype=float)
                                      for key in ['perf', 'rt_mean', 'rt_std'])
            low = high = None
        if any(values.shape != x.shape for values in (perf, rt_mean, rt_std)):
            raise ValueError('Evidence strengths and behavioral summaries must align')
        color = group.get('color', f'C{i % 10}')
        any_choice |= bool(np.isfinite(perf).any())
        any_rt |= bool(np.isfinite(rt_mean).any())
        err = None if low is None else np.maximum([perf-low, high-perf], 0.)
        ax.errorbar(x, perf, yerr=err, fmt='o-', lw=1.5, ms=4.8,
                    capsize=2.5, color=color, clip_on=False,
                    label=group.get('label', 'Choice probability'))
        ax_rt.errorbar(x, rt_mean, yerr=rt_std, fmt='s--', lw=1.5, ms=4.5,
                       capsize=2.5, color=color, clip_on=False)
    ax.set_ylabel(r'$P(E_R\mid\mathrm{decision})$')
    ax.set_ylim(0., 1.035)
    ax_rt.set_ylabel('Decision time (ms)')
    ax_rt.set_xlabel('Evidence strength (%)')
    # Set the scale before limits so zero retains a visible linear segment.
    ax_rt.set_xscale('symlog', linthresh=3.2, linscale=.65)
    ax_rt.set_xlim(min(0., float(x.min())), max(60., float(x.max())*1.1))
    ax_rt.set_xticks(x, [f'{value:g}' for value in x])
    ax_rt.xaxis.set_minor_locator(NullLocator())
    ax.tick_params(axis='x', labelbottom=False)
    for panel, letter in [(ax, '(a)'), (ax_rt, '(b)')]:
        panel.spines['top'].set_visible(False)
        panel.spines['right'].set_visible(False)
        panel.tick_params(direction='out', length=4, width=.8)
        panel.text(.035, .95, letter, transform=panel.transAxes,
                   ha='left', va='top', fontsize=12)
    if groups:
        ax.legend(loc='lower right', frameon=False, fontsize=9)
    if not any_choice:
        ax.text(.5, .5, 'Choice probability undefined: no valid decisions',
                ha='center', transform=ax.transAxes)
    if not any_rt:
        ax_rt.set_yticks([])
        ax_rt.text(.5, .5, 'RT undefined: no valid decisions',
                   ha='center', transform=ax_rt.transAxes)
    fig.subplots_adjust(left=.16, right=.97, top=.95, bottom=.14, hspace=.12)
    return fig, ax, ax_rt


def plot_perf_rt_on_figure(strength_list, perf, rt_mean, rt_std, fig=None, ax=None,
                           summaries=None):
    """Compatibility adapter for the shared two-panel behavioral display.

    Legacy array calls still work; pass summaries to show nominal Wilson 95%
    intervals based on actual decision counts.
    """
    axes = None
    if ax is not None:
        fig = ax.figure
        grid = ax.get_subplotspec().subgridspec(2, 1, hspace=.12)
        ax.remove()
        first = fig.add_subplot(grid[0])
        axes = (first, fig.add_subplot(grid[1], sharex=first))
    group = dict(perf=perf, rt_mean=rt_mean, rt_std=rt_std)
    if summaries is not None:
        group['summaries'] = summaries
    return plot_behavioral_summary_on_figure(strength_list, [group], fig, axes)
