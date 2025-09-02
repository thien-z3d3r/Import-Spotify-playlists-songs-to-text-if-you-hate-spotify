import requests
import base64
import json
import os
from datetime import datetime
from urllib.parse import urlencode

def get_access_token_manual():
    """Manual method to get access token"""
    CLIENT_ID = "your_client_id_here"
    CLIENT_SECRET = "your_client_secret_here"
    
    # Try multiple redirect URIs
    redirect_options = [
        'https://example.com/callback',
        'http://localhost:8080/callback',
        'http://127.0.0.1:8080/callback'
    ]
    
    print("If you're having redirect URI issues, try these in your Spotify app settings:")
    for uri in redirect_options:
        print(f"  - {uri}")
    
    redirect_uri = input(f"\nWhich redirect URI did you set in your Spotify app? (press Enter for default): ").strip()
    if not redirect_uri:
        redirect_uri = 'https://example.com/callback'
    
    # Step 1: Get authorization URL
    auth_url = "https://accounts.spotify.com/authorize"
    params = {
        'client_id': CLIENT_ID,
        'response_type': 'code',
        'redirect_uri': redirect_uri,
        'scope': 'playlist-read-private playlist-read-collaborative user-library-read'
    }
    
    authorization_url = f"{auth_url}?{urlencode(params)}"
    
    print("\n1. Go to this URL in your browser:")
    print(authorization_url)
    print("\n2. Log in and authorize the app")
    print("3. After authorization, copy the 'code' parameter from the URL")
    print("   (The URL will look like: [your-redirect-uri]?code=XXXXXXXX)")
    print("   Just copy the part after 'code=' (ignore any error page)")
    
    auth_code = input("\n4. Paste the authorization code here: ").strip()
    
    # Remove any extra parts if user copied more than needed
    if 'code=' in auth_code:
        auth_code = auth_code.split('code=')[1].split('&')[0]
    
    # Step 2: Exchange code for access token
    token_url = "https://accounts.spotify.com/api/token"
    
    auth_string = f"{CLIENT_ID}:{CLIENT_SECRET}"
    auth_b64 = base64.b64encode(auth_string.encode()).decode()
    
    headers = {
        'Authorization': f'Basic {auth_b64}',
        'Content-Type': 'application/x-www-form-urlencoded'
    }
    
    data = {
        'grant_type': 'authorization_code',
        'code': auth_code,
        'redirect_uri': redirect_uri
    }
    
    print("Exchanging code for access token...")
    response = requests.post(token_url, headers=headers, data=data)
    token_data = response.json()
    
    if 'access_token' in token_data:
        print("✅ Successfully got access token!")
        return token_data['access_token']
    else:
        print(f"❌ Error getting token: {token_data}")
        print("\nTroubleshooting tips:")
        print("1. Make sure the redirect URI in your Spotify app EXACTLY matches what you entered")
        print("2. The authorization code expires quickly - try getting a fresh one")
        print("3. Make sure you copied only the code part, not the full URL")
        return None

def get_user_playlists(access_token):
    """Get all user playlists"""
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    playlists = []
    url = "https://api.spotify.com/v1/me/playlists"
    
    while url:
        response = requests.get(url, headers=headers, params={'limit': 50})
        if response.status_code != 200:
            print(f"Error fetching playlists: {response.status_code} - {response.text}")
            break
            
        data = response.json()
        
        for playlist in data['items']:
            playlists.append({
                'id': playlist['id'],
                'name': playlist['name'],
                'description': playlist.get('description', ''),
                'total_tracks': playlist['tracks']['total'],
                'public': playlist['public'],
                'owner': playlist['owner']['display_name']
            })
        
        url = data['next']
    
    return playlists

def get_liked_songs(access_token):
    """Get liked songs (saved tracks)"""
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    songs = []
    url = "https://api.spotify.com/v1/me/tracks"
    
    while url:
        response = requests.get(url, headers=headers, params={'limit': 50})
        if response.status_code != 200:
            print(f"Error: {response.status_code} - {response.text}")
            break
            
        data = response.json()
        
        for item in data['items']:
            track = item['track']
            if track:  # Check if track exists (sometimes it can be None)
                song_info = extract_track_info(track)
                songs.append(song_info)
        
        url = data['next']
        print(f"Fetched {len(songs)} liked songs so far...")
    
    return songs

def get_playlist_tracks(access_token, playlist_id):
    """Get all tracks from a specific playlist"""
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    songs = []
    url = f"https://api.spotify.com/v1/playlists/{playlist_id}/tracks"
    
    while url:
        response = requests.get(url, headers=headers, params={'limit': 50})
        if response.status_code != 200:
            print(f"Error: {response.status_code} - {response.text}")
            break
            
        data = response.json()
        
        for item in data['items']:
            track = item.get('track')
            if track and track.get('id'):  # Check if track exists and has an ID
                song_info = extract_track_info(track)
                songs.append(song_info)
        
        url = data['next']
        print(f"Fetched {len(songs)} tracks so far...")
    
    return songs

def extract_track_info(track):
    """Extract relevant information from a track object"""
    return {
        'name': track['name'],
        'artist': ', '.join([artist['name'] for artist in track['artists']]),
        'album': track['album']['name'],
        'release_date': track['album']['release_date'],
        'duration_ms': track['duration_ms'],
        'popularity': track['popularity'],
        'spotify_url': track['external_urls']['spotify']
    }

def find_playlist_by_name(playlists, search_name):
    """Find playlist by name (case-insensitive partial match)"""
    search_name = search_name.lower()
    matches = []
    
    for playlist in playlists:
        if search_name in playlist['name'].lower():
            matches.append(playlist)
    
    return matches

def export_songs_to_file(songs, playlist_name="playlist"):
    """Export songs to text files"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = "".join(c for c in playlist_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
    safe_name = safe_name.replace(' ', '_')
    
    filename = f"spotify_{safe_name}_{timestamp}.txt"
    simple_filename = f"spotify_{safe_name}_simple_{timestamp}.txt"
    
    # Detailed export
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f"Spotify Playlist: {playlist_name}\n")
        f.write(f"Exported on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Total songs: {len(songs)}\n")
        f.write("=" * 50 + "\n\n")
        
        for i, song in enumerate(songs, 1):
            f.write(f"{i}. {song['name']}\n")
            f.write(f"   Artist(s): {song['artist']}\n")
            f.write(f"   Album: {song['album']}\n")
            f.write(f"   Release Date: {song['release_date']}\n")
            f.write(f"   Duration: {format_duration(song['duration_ms'])}\n")
            f.write(f"   Popularity: {song['popularity']}/100\n")
            f.write(f"   Spotify URL: {song['spotify_url']}\n")
            f.write("-" * 40 + "\n")
    
    # Simple export
    with open(simple_filename, 'w', encoding='utf-8') as f:
        f.write(f"Spotify Playlist: {playlist_name} - Simple List\n")
        f.write("=" * 35 + "\n\n")
        for i, song in enumerate(songs, 1):
            f.write(f"{i}. {song['artist']} - {song['name']}\n")
    
    # Print full paths
    full_path = os.path.abspath(filename)
    simple_full_path = os.path.abspath(simple_filename)
    
    print(f"✅ Successfully exported {len(songs)} songs to:")
    print(f"   {full_path}")
    print(f"✅ Also created simple list at:")
    print(f"   {simple_full_path}")

def format_duration(duration_ms):
    """Convert milliseconds to MM:SS format"""
    seconds = duration_ms // 1000
    minutes = seconds // 60
    seconds = seconds % 60
    return f"{minutes}:{seconds:02d}"

def main():
    print("Spotify Playlist Exporter\n")
    
    # Get access token
    access_token = get_access_token_manual()
    if not access_token:
        print("Failed to get access token. Please try again.")
        return
    
    print("✅ Got access token! Fetching your playlists...")
    
    # Get all playlists
    playlists = get_user_playlists(access_token)
    if not playlists:
        print("No playlists found or error occurred.")
        return
    
    print(f"\nFound {len(playlists)} playlists:")
    print("=" * 50)
    
    # Show options
    print("0. Liked Songs")
    for i, playlist in enumerate(playlists, 1):
        print(f"{i}. {playlist['name']} ({playlist['total_tracks']} tracks)")
    
    print("\nOptions:")
    print("- Enter a number to select a playlist")
    print("- Type part of a playlist name to search")
    print("- Type 'all' to export all playlists")
    
    choice = input("\nYour choice: ").strip()
    
    if choice.lower() == 'all':
        # Export all playlists
        print("\nExporting all playlists...")
        
        # Export liked songs first
        print("\n1. Exporting Liked Songs...")
        liked_songs = get_liked_songs(access_token)
        if liked_songs:
            export_songs_to_file(liked_songs, "Liked_Songs")
        
        # Export each playlist
        for i, playlist in enumerate(playlists, 2):
            print(f"\n{i}. Exporting '{playlist['name']}'...")
            songs = get_playlist_tracks(access_token, playlist['id'])
            if songs:
                export_songs_to_file(songs, playlist['name'])
        
        print(f"\n🎉 Exported all {len(playlists) + 1} playlists!")
        
    elif choice == '0':
        # Export liked songs
        print("Exporting Liked Songs...")
        songs = get_liked_songs(access_token)
        if songs:
            export_songs_to_file(songs, "Liked_Songs")
        
    elif choice.isdigit():
        # Export specific playlist by number
        playlist_index = int(choice) - 1
        if 0 <= playlist_index < len(playlists):
            selected_playlist = playlists[playlist_index]
            print(f"Exporting '{selected_playlist['name']}'...")
            songs = get_playlist_tracks(access_token, selected_playlist['id'])
            if songs:
                export_songs_to_file(songs, selected_playlist['name'])
        else:
            print("Invalid playlist number!")
    
    else:
        # Search for playlist by name
        matches = find_playlist_by_name(playlists, choice)
        if not matches:
            print(f"No playlists found matching '{choice}'")
            return
        
        if len(matches) == 1:
            # Single match found
            selected_playlist = matches[0]
            print(f"Found playlist: '{selected_playlist['name']}'")
            print("Exporting...")
            songs = get_playlist_tracks(access_token, selected_playlist['id'])
            if songs:
                export_songs_to_file(songs, selected_playlist['name'])
        else:
            # Multiple matches found
            print(f"\nFound {len(matches)} matching playlists:")
            for i, playlist in enumerate(matches, 1):
                print(f"{i}. {playlist['name']} ({playlist['total_tracks']} tracks)")
            
            try:
                selection = int(input("\nSelect playlist number: ")) - 1
                if 0 <= selection < len(matches):
                    selected_playlist = matches[selection]
                    print(f"Exporting '{selected_playlist['name']}'...")
                    songs = get_playlist_tracks(access_token, selected_playlist['id'])
                    if songs:
                        export_songs_to_file(songs, selected_playlist['name'])
                else:
                    print("Invalid selection!")
            except ValueError:
                print("Please enter a valid number!")

if __name__ == "__main__":
    main()