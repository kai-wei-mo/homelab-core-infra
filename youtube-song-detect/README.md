# youtube-song-detect

https://song-detect.home.chaewon.io (`songs` and `youtube-song-detect` redirect to it)

App source: https://github.com/kai-wei-mo/youtube-song-detect

## How it runs

- The controller serves the site
- Spawns workers to do the Shazam lookups, one per node, because Shazam rate-limits by IP address
- KEDA reads `/work/scale` on the controller to size the workers
- Workers keep the controller awake (because the controller runs on my spot node which will clean it up if I close the browser)

## Add a worker node type

Copy `worker/base`. AWS autoscaling is in [`cluster-autoscaler-aws`](../cluster-autoscaler-aws).

## Spotify

Optional. Create a secret named `youtube-song-detect-spotify` with keys `client-id` and `client-secret`, and register the redirect URI (e.g. `https://song-detect.home.chaewon.io/api/auth/callback`). This allows users to log in with their Spotify account and save songs directly to their library.
