#include "Rte_RearViewManager.h"

/* Gear R engages the rear view; leaving R keeps it on until 15 km/h (a typical rule). */
#define SPEED_OFF_RAW ((VehicleSpeed_T)(15u * 64u))   /* 1/64 km/h per bit */

void RearViewManager_Init(void)
{
    (void)Rte_Write_RearViewReq_RearViewReq(RearView_Off);
}

static RearViewReq_T decide(Gear_T gear, VehicleSpeed_T speed, RearViewReq_T last)
{
    if (gear == Gear_R) { return RearView_On; }
    if ((last == RearView_On) && (speed < SPEED_OFF_RAW)) { return RearView_On; }
    return RearView_Off;
}

static RearViewReq_T g_last = RearView_Off;

void RearViewManager_OnGear(void)       /* DataReceivedEvent on Gear: fast reaction */
{
    Gear_T gear;
    if (Rte_Read_Gear_Gear(&gear) == RTE_E_OK) {
        g_last = decide(gear, 0u, g_last);
        (void)Rte_Write_RearViewReq_RearViewReq(g_last);
    }
}

void RearViewManager_Run(void)          /* TimingEvent 20 ms: speed-dependent switch-off */
{
    Gear_T gear;
    VehicleSpeed_T speed;
    Std_ReturnType r1 = Rte_Read_Gear_Gear(&gear);
    Std_ReturnType r2 = Rte_Read_VehicleSpeed_VehicleSpeed(&speed);
    if ((r1 == RTE_E_OK) && (r2 == RTE_E_OK)) {
        g_last = decide(gear, speed, g_last);
    } else {
        g_last = RearView_Off;            /* invalid or timed-out input: safe default */
    }
    (void)Rte_Write_RearViewReq_RearViewReq(g_last);
}
