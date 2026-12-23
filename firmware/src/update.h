#pragma once
#include <Arduino.h>
#include "canvas.h"

void updateBoot();                                              // call first: notices an update that was taken back
void updateWorks();                                             // the server answered: keep this firmware
void updateMind();                                              // new firmware that can't reach the server goes back to the old one
bool updateWanted(const char* offer);                           // is this something new to us?
void updateInstall(const char* offer, Canvas& c);               // gets it from the server and restarts the wall
