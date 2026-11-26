#ifndef RTE_TYPE_H
#define RTE_TYPE_H
#include "Rte.h"
typedef uint8 Gear_T;          /* COMPU-METHOD TEXTTABLE */
#define Gear_P ((Gear_T)0u)
#define Gear_R ((Gear_T)1u)
#define Gear_N ((Gear_T)2u)
#define Gear_D ((Gear_T)3u)
#define Gear_Error ((Gear_T)4u)
#define Gear_NotAvailable ((Gear_T)5u)
typedef uint16 VehicleSpeed_T; /* LINEAR, 1/64 km/h per bit */
typedef uint8 RearViewReq_T;
#define RearView_Off ((RearViewReq_T)0u)
#define RearView_On ((RearViewReq_T)1u)
#endif
