from appworld import AppWorld

TASK_ID = "82e2fac_1"

with AppWorld(
    task_id=TASK_ID,
    experiment_name="inspect_main_user",
    add_login_shortcut=True,
    allow_datetime_change=True
) as world:
    MainUser = world.models.admin.MainUser
    SpotifyUser = world.models.spotify.User

    main_users = MainUser.find_all()
    print("Main users:")
    for user in main_users:
        print(user)

    main_user = main_users[0]
    print("\nSelected main user:")
    print(main_user)

    spotify_users = SpotifyUser.find_all()
    print("\nMatching Spotify users by email:")
    for su in spotify_users:
        if su.email == main_user.email:
            print(su)