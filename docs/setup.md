# Setting up the server

You need a computer that is always on and has Docker: a NAS, a mini PC, a Raspberry Pi with a 64-bit system.
It was built and runs on Unraid (x86); other systems should work the same way but haven't been tried.

## 1. Start it

```sh
git clone https://github.com/pbarcio/flightwall-mini
cd flightwall-mini
mkdir data
cp config.example.json data/config.json
chmod 600 data/config.json
```

Edit `data/config.json`:

- Set `lat` and `lon` to your home. They stay on your server.
- **Delete the parts you don't have** (`tautulli`, `sonarr`, `radarr`, `ha`). Planes and the clock need none of them.

The smallest file that works:

```json
{ "lat": 39.7392, "lon": -104.9903 }
```

Set your time zone in `docker-compose.yml`. The container runs as user 1000, which has to own the data folder.
If `id -u` says something else, change `user:` there too. Then:

```sh
docker compose up -d --build
```

Open `http://YOUR-SERVER:8770`. You see the wall's picture live, before you have touched any hardware.

Without docker compose (on Unraid, for example): copy `deploy.env.example` to `deploy.env`, fill it in and run `./deploy.sh`.
It also runs the tests first. When a new version doesn't come up, the one before goes on, and `./deploy.sh back` returns to it any time.

**Your own domain** in front of it, like `wall.example.com`? Put it into `config.json`: `"hosts": ["wall.example.com"]`. The wall's page only
answers to plain addresses, names without a dot, names for home networks (`.local`, `.lan`, `.home.arpa`…) and the names listed there. That way
another website can't read it through your browser. There is no login, so don't put it on the internet without one in front.

## 2. Make it yours

Everything else is on the page:

- **Screens:** switch them on and off, drag them into your order, set how long each stays. The play button shows an example on the wall.
- **Flights:** follow a flight by its number.
- **Settings:** your airport (the nearest one to begin with), brightness, hours in which the wall is off (your apps and FlightAware aren't asked anything then), how far to look for planes, how long you drive to the airport.
- **Connections:** what is connected, and what isn't answering.

## Connect your apps

After a change to `config.json`, restart the container: `docker compose restart`.

If your apps run in Docker on the same computer, `http://192.168.x.x:PORT` works. If you gave Sonarr or Radarr a URL base, add it to
the address, like `http://192.168.1.20:8989/sonarr`.

**Plex** (now playing, somebody pressed play): goes through [Tautulli](https://tautulli.com/). The key is in Tautulli under Settings,
Web Interface.

**Sonarr and Radarr** (arrivals at home, and the title logos): each key is under Settings, General.

**Home Assistant** (`ha`): make a long-lived access token on your profile page, under Security. Then name what you have; leave out what you don't:

| Name | What it does |
| --- | --- |
| `bell` | a `binary_sensor` that turns on when somebody rings |
| `tv` | a `media_player`: the wall can dim while it plays |
| `weather` | a `weather` entity, for the clock screen |

**The airport's timetable:** without a key the airport board knows what the free radar sees: landing, landed, taxiing, departed. Cities, gates,
delays and what leaves next come from [FlightAware AeroAPI](https://www.flightaware.com/commercial/aeroapi/).

1. Sign up for the Personal plan and make an API key in its portal.
2. Paste it on the wall's page under Connections, Airport timetable.

In December 2026 that plan was for personal use, with the first $5 of each month free, and a page of 15 flights cost $0.005. Check that this
still holds. The wall asks for the whole day at 7 AM and for changes every hour until 8 PM. Even at a small airport that comes close to $4.50 a month.
It compares its own count with FlightAware's and stops for the month at $4.50; a busy airport gets there sooner. Those limits are at the top of `app/airport.py`.

**Flighty** (your flights and those of your friends): needs a Mac that is always on, with the Flighty app open. The server reads the app's database
over SSH and changes nothing in it.

1. On the Mac: System Settings, General, Sharing, turn on **Remote Login**, and in its options allow **full disk access for remote users**.
2. Let the server sign in with a key: `ssh-keygen -t ed25519 -f ~/.ssh/mac` and `ssh-copy-id -i ~/.ssh/mac YOU@YOUR-MAC`.
3. Try it. `--me` is the name the wall uses for you:

   ```sh
   python3 tools/flighty_sync.py data/flighty.json --mac YOU@YOUR-MAC --key ~/.ssh/mac --me Alex
   ```

4. Let cron run it every 15 minutes:

   ```
   */15 * * * * python3 /path/to/flightwall-mini/tools/flighty_sync.py /path/to/flightwall-mini/data/flighty.json --mac YOU@YOUR-MAC --key /home/you/.ssh/mac --me Alex
   ```

5. In Flighty's Dock menu choose Options, **Open at Login**. It probably only gets news while it is open, and the page tells you when it isn't.

This reads another app's private files, so an update of Flighty can break it.

**Stories** is my own library app and isn't available yet. Leave it out and the page doesn't mention it.

## Updating

```sh
git pull
docker compose up -d --build
```

The wall reconnects by itself within seconds.

## When something is wrong

- **A connection says "Not answering":** the page shows the kind of error next to it. `HTTP 401` means a wrong key.
- **"The wall doesn't know itself by this name":** add the name to `hosts` in `config.json`, see [above](#1-start-it).
- **The container keeps restarting:** `docker logs flightwall`. Most often the data folder belongs to another user, or `config.json` has a comma too many.
- **No planes at all:** the free plane service allows one question a second for each home. Don't run two copies of the server.
- **The wall says "Waiting for server":** see [the wall's side](flashing.md#when-something-is-wrong).
