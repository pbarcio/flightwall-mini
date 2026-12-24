# Opening the wall and putting the firmware on it

About half an hour, most of it careful unscrewing. Do [the server](setup.md) first, so the wall has something to show.

You need:

- a Phillips screwdriver and a soft towel
- a **USB-A to USB-A data cable**. A USB-C to USB-A cable did not work here, neither on a Mac nor on a Windows PC
- a **Linux computer with Docker** and a normal USB-A port; your server is fine

## 1. Open it

1. **Unplug the wall** and lay it on the towel, screen down. The LEDs along the edge break off easily, so don't press on them.
2. Take out the **four screws on the back**, one near each corner.
3. The **screen comes out at the front**. The back and the frame are one piece, so don't pry at the back.
4. Go slowly: the screen and the board are joined by a ribbon cable and a power cable. Leave both plugged in.

If the screen sits tight, put the four screws back in by only 3 or 4 turns, hold the wall just above the towel with the screen facing down, and
press lightly on one screw after the other. (That is a tip, not something we needed to prove.)

## 2. Check the board

Compare before you go on. The firmware is only for this board:

| Look for | Should be |
| --- | --- |
| Name printed on the board | **HD-WF2** (ours: rev V7.2) |
| Main chip | **ESP32-S3** |
| Label next to the ribbon cable | **75EX1** |
| USB | one full-size USB-A port on the board |

If anything is different, stop here. The pins are in `firmware/src/panel.cpp` if you want to adapt it.

## 3. Build the firmware

On the Linux computer, in the project folder:

```sh
cp deploy.env.example deploy.env      # if you haven't yet
```

In `deploy.env`, set `WALL_SERVER` to your server's address, like `192.168.1.20:8770`. The wall suggests it during its setup, and you can still change
it on the phone. Then:

```sh
cd firmware
./build.sh
```

The first time takes some minutes, because it downloads the compiler. It ends with the version and a checksum.

## 4. Save the original, then install

**Keep the wall's own power unplugged the whole time.** The board runs on the USB cable, and two power supplies at once can damage something.

Connect the board's USB-A port to the computer with the A-to-A cable. Then, as root:

```sh
./usb.sh look        # is it the right board? Changes nothing
./usb.sh backup      # saves the original software and checks the copy
./usb.sh install     # writes the new firmware
```

- `install` refuses to run without a good backup of this very board, and `look` stops if the board is locked or has another memory size.
- **Keep the backup private:** it holds your Wi-Fi password. It is in `~/flightwall-original` unless you set `WALL_SAFE`. Copy it somewhere safe too.
- If the board isn't found, hold the button on it while you plug the cable in, then try again.

**To go back** to the original at any time: `./usb.sh restore`.

## 5. Join your Wi-Fi

The wall now shows a QR code.

1. Scan it with your phone's camera and tap to join **Wall-Setup**. Or join by hand: the 8 digits on the wall are the password.
2. The wall says "Phone is in", and a page opens on the phone within a few seconds. If it doesn't, scan the wall's new code, or open `http://192.168.4.1`.
   If the wall says "Scan again", the phone left its network: just scan the code once more.
3. Pick your Wi-Fi and type its password. It has to be a **2.4 GHz** network; the chip can't use 5 GHz. A hidden network goes under
   **Another network**.
4. Check the server address under **More**, and tap **Connect**.

The wall says "Connected" and shows the picture from your server. It is dim during the setup; after that the brightness on the page counts.

If your Wi-Fi keeps devices apart (a guest or IoT network), let the wall reach your server on TCP port 8770. It needs nothing else, not even the internet.

## 6. Close it

1. Take the **USB cable out first**, wait ten seconds, and plug in the wall's own power. You should see "Starting", then "Joining Wi-Fi", then your picture.
2. Leave it on for ten minutes and look for wrong or flickering dots.
3. Unplug it, push the screen back in, and put the four screws back.

You won't need the cable again.

## Later: new firmware over Wi-Fi

New screens don't need this. If you change the wall's own program, raise the number in `firmware/VERSION` and run:

```sh
./build.sh --publish
```

Every connected wall gets it within seconds and restarts. A new version is on trial for five minutes: if it crashes or doesn't hear the server, the
wall goes back to the old one by itself and doesn't take that version again. We tried it with one that crashes on purpose. So leave the wall plugged
in for those minutes. Every five minutes the wall also tells the server its signal and free memory, see `walls` at `http://YOUR-SERVER:8770/api/status`.

If the data folder isn't `./data`, set `DATA` in `deploy.env`.

## When something is wrong

- **Black, but the POWER light on the board is on:** unplug it for a full ten seconds and plug it back in. It helped here after moving the wall quickly
  from one socket to another. If it stays black, check the ribbon cable and the power wires.
- **"Waiting for server":** the server is off, or a firewall is in between. Test it from a phone in the same Wi-Fi: `http://YOUR-SERVER:8770` has to open.
- **"No Wi-Fi" or a new password:** after two minutes without Wi-Fi the QR code comes back by itself.
- **Start the setup again:** turn the wall on and off three times within a few seconds each, or hold the S1 button on the board for 3 seconds.
- **Single wrong dots, often red:** the panel gets its data too fast. Our panel needed `HZ_16M` in `firmware/src/panel.cpp`; the faster setting showed them.
- **Why did it restart?** The wall reports it when it reconnects: `docker logs flightwall`, "starts since last time".
