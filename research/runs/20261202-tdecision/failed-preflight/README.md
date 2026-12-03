# First preflight failure
Run 46974213087, source 48922ee364f460996584a21cee77ba0a918a927b, artifact 15657991316.
CPU build, pinned weights, health and model identity succeeded. First attention-log
grep failed before Python inference; no model decisions observed. Pinned upstream
common/log.cpp maps GGML_LOG_LEVEL_INFO to LOG_LEVEL_TRACE (4), while default
verbosity is 3. Preserve guards; increase log verbosity to 4, not a model change.
