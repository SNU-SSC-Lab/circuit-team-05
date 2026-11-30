# Offline calibration, SPEC 0026. Run inside a new output directory.
# env BENCH_LEF, REFERENCE_SPEF, MODEL_MODE(v1/v2), CORNER, RULES
foreach name {BENCH_LEF REFERENCE_SPEF MODEL_MODE CORNER RULES} {
    if {![info exists env($name)] || $env($name) eq ""} { error "Missing environment variable $name" }
}
foreach name {BENCH_LEF REFERENCE_SPEF} {
    if {![file isfile $env($name)] || [file size $env($name)] == 0} { error "Missing or empty $name" }
}
if {$env(MODEL_MODE) ni {v1 v2}} { error "MODEL_MODE must be v1 or v2" }
if {$env(CORNER) ni {typical bestRC worstRC}} { error "Unknown CORNER" }
if {[file exists $env(RULES)]} { error "RULES already exists; use a new output path" }
if {![file isdirectory [file dirname $env(RULES)]]} { error "Output directory must already exist" }
set stream [open $env(REFERENCE_SPEF) r]
set reference [read $stream]
close $stream
if {[regexp -all -line {^\*D_NET[ \t]} $reference] != 42444} {
    error "Reference must cover all 42444 nets of this standard bench"
}
unset reference
read_lef $env(BENCH_LEF)
bench_wires -len 100 -all -w_list "1 1.25 2 4 8 25"
if {$env(MODEL_MODE) eq "v1"} {
    bench_read_spef $env(REFERENCE_SPEF)
    write_rules -dir [file dirname $env(RULES)] -file [file tail $env(RULES)]
} elseif {$env(MODEL_MODE) eq "v2"} {
    gen_rcx_model -spef_file_list [list $env(REFERENCE_SPEF)] -corner_list [list $env(CORNER)] -out_file $env(RULES) -version 2.0
} else {
    error "MODEL_MODE must be v1 or v2"
}
if {![file isfile $env(RULES)] || [file size $env(RULES)] == 0} { error "No rules were generated" }
