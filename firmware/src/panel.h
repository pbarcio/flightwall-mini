#pragma once
#include "canvas.h"

bool panelStart();
void panelShow(Canvas& c);     // sends the rows that changed
void panelLight(int percent);  // 0 to 100
