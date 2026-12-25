# FlightWall Mini, run by your own server

New firmware for a retail **FlightWall Mini** (the 128 x 64 LED wall) and a small server that draws everything it shows:
planes over your house, your airport's arrivals and departures, friends' flights, what is playing on Plex, new shows and
movies, the doorbell, clock and weather.

![Every screen, with made-up data](docs/screens.png)

- **The wall does very little.** It joins your Wi-Fi and shows the picture your server sends. New screens never need new firmware.
- **The server does the rest.** One Docker container in Python. It draws 12 pictures a second and has a web page to set everything up.
- **You can go back.** The original software is saved before anything is written, and one command puts it back.
- **No wall yet?** The web page shows a live picture of it, so you can run and try the server without any hardware.

## Before you start

- This was built and tested on **one** wall: a Mini with a fixed power cable, and inside it a Huidu **HD-WF2** board (rev V7.2) with
  an **ESP32-S3** chip. Newer Minis with USB-C ports may be different inside. Look before you flash.
- Opening the wall probably ends your warranty, and you do all this at your own risk.
- This is a hobby project. It has nothing to do with the makers of FlightWall.

## The steps

1. **[Start the server](docs/setup.md)** and look at the picture on its page. Ten minutes, no hardware needed.
2. **[Open the wall and put the firmware on it](docs/flashing.md).** You need a screwdriver, a USB-A to USB-A data cable, and a
   Linux computer with Docker.
3. **Scan the QR code** on the wall with your phone, pick your Wi-Fi, and the wall shows the server's picture.
4. **[Connect what you have](docs/setup.md#connect-your-apps):** Plex, your media library, Home Assistant, Flighty, the airport's timetable.
   All of it is optional. Planes overhead and the clock work without any account.

## What it can show

In turn, in the order you drag them into, each for as long as you like:

| Screen | Needs |
| --- | --- |
| Planes overhead: airline, route, type, height, which way it flies and where to look | nothing |
| Airport board: landed, landing, taxiing and departed | nothing |
| ...with cities, gates, delays and what leaves next | a FlightAware AeroAPI key (has a free monthly allowance) |
| Followed flights: when they leave, where they are, when they land | a flight number, or the Flighty app on a Mac |
| Picking someone up: when to leave for the airport | the same |
| Now playing | Plex with Tautulli |
| Arrivals at home: new and coming shows and movies | a media library manager, see [the setup](docs/setup.md#connect-your-apps) |
| Clock and weather | Home Assistant, for the weather |
| Santa, on Christmas Eve: where he is and when he is at your house | nothing |

And news that jumps the line: a plane comes over, a rare or military plane, somebody you know flies by, somebody pressed play,
something new at home, the doorbell. After it the wall goes back to the screen it interrupted, for the time it had left.

From December to February it snows between the screens. There is a switch for that on the page, under Speed.

### And once a year

![Santa flies around the wall in the snow, with Rudolph in front](docs/santa.gif)

From December 23 to 25 Santa takes the first spot, with Rudolph in front and a string of Christmas lights behind the sleigh (or sparkles, there
is a switch on the page). The wall shows which city he is in, how long until he reaches you, how
many gifts he has left behind and how far away he is. On a second screen the earth turns under him, past every stop he has made. When he comes
into a city, that jumps the line: he flies past the Eiffel Tower, the Colosseum or whatever stands there, and presents come down on parachutes.
As long as he is there, the city keeps its place in the round.
There is a moving picture for each of his more than 100 stops, and for your house too.

![The earth turns under Santa, then he flies into Paris, Rome and your house](docs/santa-world.gif)

The server works out his route from the time zones, around midnight in every place, so it needs no account and asks nobody. Do you live by the
sea? `"lighthouse": true` in `config.json` puts a lighthouse next to your house. And he can come to your real house: paint it as a PNG of
128×64 dots with a transparent background (the ground begins at row 58, the lighthouse needs the last 24 dots on the right) and save it as
`house.png` in the data folder. An animated PNG moves at its own speed, so the lights on your
roof can blink.

When he is back at the North Pole, the wall shows your house and "Merry Christmas!" for the rest of the day. A `house-morning.png` next to the
other one can look different: put your cat in the window, or have a snowball fight in the yard.

Can't wait? This shows him for a moment on any day:

```sh
curl -X POST -H "X-Wall: 1" http://YOUR-SERVER:8770/api/show/santa
```

## How it works

```
 planes, timetable, Plex, media library,
 Home Assistant, Flighty
              |
              v
   +---------------------+   pictures    +------------+
   |  the server         | ------------> |  the wall  |
   |  (port 8770)        |  over Wi-Fi   | (ESP32-S3) |
   +---------------------+               +------------+
              |
              v
 web page: live picture, screens, order, speed, keys
```

| Folder | What |
| --- | --- |
| `app/` | The server. `sources.py`, `airport.py` and `stories.py` get the news, `turns.py` decides whose turn it is, `scenes.py` draws every screen, `static/` is the page |
| `firmware/` | The wall's own program (C++, PlatformIO), `build.sh` and `usb.sh` |
| `tools/` | Flighty reader, picture of all screens, fonts for the firmware |
| `tests/` | `tests.test_wall` for the server, `tests.test_firmware` runs the wall's own C++ against it |

**Make your own screen:** write a function in `app/scenes.py` that draws into a 128 x 64 canvas from a plain dict, add it to `ALL`,
give it a sample in `app/samples.py`, and put it into the line in `app/turns.py` and `Wall.screens()` in `app/server.py`.

## Privacy

- Your position stays on your server. The plane service is only asked about the area around the nearest airport.
- Keys stay in the data folder, readable by the server only. The page takes keys but never shows them again.
- The page has no sign-in. Keep it inside your home network, or put it behind a proxy that asks who you are. Don't open port 8770 to the internet.

## Thanks to

- [TheFlightWall_OSS](https://github.com/AxisNimble/TheFlightWall_OSS), which gave the idea. No code of it is used here.
- [mattackerman808/flightwall](https://github.com/mattackerman808/flightwall), who showed that a retail Mini can be flashed and brought back.
- [HD-WF1-WF2-LED-MatrixPanel-DMA](https://github.com/mrcodetastic/HD-WF1-WF2-LED-MatrixPanel-DMA) for the pins of the board, and
  [ESP32-HUB75-MatrixPanel-DMA](https://github.com/mrcodetastic/ESP32-HUB75-MatrixPanel-DMA) for driving the panel.
- [adsb.fi](https://adsb.fi/) for plane positions (free for personal use), [adsbdb](https://www.adsbdb.com/) and
  [VRS standing data](https://github.com/vradarserver/standing-data) for routes,
  [airline-logos](https://github.com/Jxck-S/airline-logos), [OurAirports](https://ourairports.com/data/) for the list of airports.
- [Natural Earth](https://www.naturalearthdata.com/) for the globe under Santa.
- [flighty-mcp](https://github.com/LukasHaas/flighty-mcp) for how to read Flighty's database.
- [QR Code generator](https://www.nayuki.io/page/qr-code-generator-library) by Project Nayuki (MIT, in `firmware/lib`), and the X11
  bitmap fonts in `fonts/` (their terms are at the top of each file).

The rest is under the [MIT License](LICENSE). Airline and app names and logos belong to their owners.
