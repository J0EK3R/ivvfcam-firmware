# Image A "hello" - project make glue read by the SDK Makefile.
# CPU0 gets its companion CPU1 image built first because the board partition
# table has an app1 slot (SUPPORT_DUAL_CORE); CPU1 is never started (SPEC-010-R005).
PRE_BUILD_TARGET :=
ifeq ($(SUPPORT_DUAL_CORE),true)
	PRE_BUILD_TARGET += $(ARMINO_SOC)_cp1
endif
