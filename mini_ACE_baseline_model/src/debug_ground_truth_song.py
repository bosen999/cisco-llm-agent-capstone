from appworld import AppWorld

TASK_ID = "82e2fac_1"

with AppWorld(
    task_id=TASK_ID,
    experiment_name="debug_ground_truth",
    add_login_shortcut=True,
    allow_datetime_change=True
) as world:
    Song = world.models.spotify.Song
    PlaylistSong = world.models.spotify.PlaylistSong
    Playlist = world.models.spotify.Playlist

    songs = Song.find_all()
    target = [s for s in songs if s.title.lower() == "a love that never was"]

    print("Target song:")
    for s in target:
        print(s)

        links = [ps for ps in PlaylistSong.find_all() if ps.song_id == s.id]
        print("\nPlaylist links:")
        for link in links:
            print(link)
            playlist = Playlist.find_one(id=link.playlist_id)
            print("Playlist:", playlist)