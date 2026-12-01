"""Figures of SI section S2: the scores of the two primary chains along the distance between checkpoint and document.

A sample of documents was scored by every annual checkpoint of its chain. The two figures follow the mean score along Δ, the
checkpoint year minus the document year: the raw pseudo-perplexity, and the score with the document and the checkpoint-year
effects removed, on which the break at Δ = 0 is estimated. The profiles are those of data/si/s09_encoders
(score_profiles.parquet), which hold every chain.
"""
import matplotlib.pyplot as plt

from . import si_s09
from .si_s09 import DARK, DELTA_HI, DELTA_LO, MUTED, RULE, SURFACE, model_style
from .style import PAPER, PATENT

MAIN_CHAINS = [('OA_BERT', 'publication', 'Papers: OA_BERT, Δ from the publication year'),
               ('Pat_BERT_filing', 'filing', 'Patents: Pat_BERT_filing, Δ from the filing year')]
MAIN_COLOR = {'OA_BERT': PAPER, 'Pat_BERT_filing': PATENT}             # the colours of papers and of patents
PROFILES = None                                                        # set by adjusted_scores


def draw_main(ycol, ylabel, title, note=None, legend='upper center'):
    """One panel: the Δ profile of column `ycol` for the manuscript's two chains, each on its training clock."""
    fig, ax = plt.subplots(figsize=(10, 4.6))
    for chain, clock, label in MAIN_CHAINS:
        colr = MAIN_COLOR[chain]
        g = PROFILES[(PROFILES.chain == chain) & (PROFILES.clock == clock)].sort_values('checkpoint_minus_document_year')
        ax.plot(g.checkpoint_minus_document_year, g[ycol], lw=2.4, color=colr, solid_capstyle='round', zorder=4, label=label)
    ax.axvline(0, color=MUTED, lw=1, ls='--', zorder=3)
    ax.set_title(title, color=DARK, loc='left', pad=8)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.set_xlabel('Δ  =  checkpoint year − document year        (left of the dashed line the checkpoint predates the document)',
                  color=MUTED)
    ax.set_facecolor(SURFACE)
    ax.grid(axis='y', color=RULE, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(colors=MUTED, length=3)
    for sp in ax.spines.values():
        sp.set_color(RULE)
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles, labels, frameon=False, loc=legend, fontsize=9, ncol=1)
    if note:
        ax.text(.99, .03, note, transform=ax.transAxes, ha='right', va='bottom', fontsize=8.5, color=MUTED, linespacing=1.4)
    ax.set_xlim(DELTA_LO - 1, DELTA_HI + 1)
    fig.patch.set_facecolor(SURFACE)
    fig.tight_layout()
    return fig


# ── from the tidy tables to the figures ──────────────────────────────────────────────────────────────────────────────────
def raw_scores(profiles):
    """The raw scores of the sampled documents along Δ for the two primary chains, papers left and patents right
    (score_profiles.parquet of data/si/s09_encoders)."""
    si_s09.PROFILES = profiles
    model_style()
    return si_s09.draw_raw(lambda primary, domain_model: [primary], False)


def adjusted_scores(profiles, chains):
    """The score with the document and the checkpoint-year effects removed, along Δ, for the two primary chains; the note
    gives the break at Δ = 0 of each chain (primary_chains.parquet): the gap between a line fitted to Δ = -8 to -1 and a line
    fitted to Δ = 0 to 8, which the note calls 8 years on either side of zero."""
    global PROFILES
    PROFILES = profiles
    by_chain = chains.set_index('chain')
    rows = [f"{name}  {by_chain.jump[chain]:+.3f} log PPPL  ({by_chain.pseudo_perplexity_change_percent[chain]:+.1f}% of PPPL, "
            f"{abs(100 * by_chain.jump_in_sd_analysed[chain]):.1f}% of one SD)"
            for name, chain in (('papers', 'OA_BERT'), ('patents', 'Pat_BERT_filing'))]
    note = ('break at Δ = 0 (local linear fits, 8 years on either side):\n' + '\n'.join(rows)).replace('-', '−')
    model_style()
    return draw_main('residual', 'residual log PPPL\n(document + checkpoint year removed)',
                     "Model-year-adjusted trajectory, the manuscript's two chains", note=note, legend='upper center')
