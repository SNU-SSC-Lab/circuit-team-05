# NSPL 5 V devices of the kit LVS deck: MOS, P2RES and diodes. Keep W/L comparison enabled.
# Both netlists are first rewritten by scripts/asic/lvs_reduce.py with the kit
# Calibre LVS deck's LVS REDUCE PARALLEL MOS YES, LVS RECOGNIZE GATES ALL,
# LVS REDUCE SPLIT GATES YES and LVS REDUCE PARALLEL RESISTORS YES (diodes are
# not merged: LVS REDUCE PARALLEL DIODES NO). Each line below names the deck
# statement it matches.
# Not done, so stricter than the deck: LVS REDUCE SERIES MOS YES (line 77,
# series MOS sharing one gate) and series-order freedom outside chains with one
# end on VDD/VSS (see lvs_reduce.py). LVS REDUCE SERIES RESISTORS YES (line 81)
# is left to Netgen, which merges series resistors of equal W and L only
# (stricter than the deck when W or L differ).

# Pin swaps. Deck: DEVICE MN(NMOS4) NGATE NGATE(G) NISD(S) NISD(D) ... (and MP with
# PISD) and DEVICE R(P2RES) PPOLYRES PPLY2(POS) PPLY2(NEG): both ends come from the
# same layer, so they are not ordered. Diodes keep POS/NEG order (PDIODE_P(POS)
# PDIODE_N(NEG), NDIODE_P(POS) NDIODE_N(NEG)): Netgen does not swap diode pins.
permute default

# Drop AS/AD/PS/PD and keep W/L. Deck: TRACE PROPERTY lists only W and L.
property default

# W and L must be equal. Deck: TRACE PROPERTY MN(NMOS4) W W 0, L L 0 (same for
# MP(PMOS4), R(P2RES), D(PDIODE), D(NDIODE)): tolerance 0. Netgen's own MOS default
# is 1 %. Chain inputs carry the W/L of the transistor they came from, so they get
# the same rule. Model names are matched without case (Netgen reads SPICE names
# without case). A side with none of these classes would silently keep Netgen's
# defaults, so it stops instead.
foreach side {-circuit1 -circuit2} {
    set found 0
    foreach model [cells list -all $side] {
        if {[regexp -nocase {^([np]mos4(_chain_gate)?|p2res|[pn]diode)$} $model]} {
            property "$side $model" tolerance {w 0} {l 0}
            incr found
        }
    }
    if {$found == 0} {
        error "netgen_setup.tcl: no nmos4/pmos4/p2res/pdiode/ndiode class in $side, W/L tolerance 0 not applied"
    }
}
