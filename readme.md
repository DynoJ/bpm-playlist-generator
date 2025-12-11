# BPM Playlist Generator

## Overview
The BPM Playlist Generator is a web application that allows users to generate Spotify playlists based on their preferred beats per minute (BPM) range. The application acts as a middleman between users and Spotify, linking their Spotify accounts and automatically saving generated playlists to their accounts.

## Blog Post
Read about the development process and technical implementation: [BPM Playlist Generator Development](https://jackbytes.tech/posts/OfeWWEBeVvjpWaZk2DKR)

## Features
- **Spotify Account Linking**: Users can authenticate with their Spotify account through the web app.
- **BPM-Based Playlist Generation**: Generate up to 50 songs per playlist based on a specified BPM range.
- **Automatic Saving**: Playlists are automatically saved to the user’s Spotify account.
- **Mobile-Friendly**: The web app is designed to be responsive and work seamlessly on mobile devices.

## Requirements
### Functional Requirements
1. **Spotify Integration**
   - The web app must allow users to link their Spotify accounts.
   - OAuth authentication must be used to securely connect to Spotify.
   
2. **Playlist Generation**
   - Users can specify a BPM range for the playlist.
   - The system should fetch and compile up to 50 songs matching the BPM criteria.
   - The generated playlist should be visible to users before saving.

3. **Playlist Saving**
   - Generated playlists should be automatically saved to the user’s Spotify account.
   - Users should be able to access their saved playlists in their Spotify library.

4. **Mobile Compatibility**
   - The app should be responsive and optimized for mobile use.
   - The user interface should be intuitive and easy to navigate.

### Technical Requirements
- **Architecture**: The project will primarily use **Flask architecture**.
- **Frontend**: React.js for a dynamic and interactive UI.
- **Backend**: Flask for handling API requests and Spotify authentication.
- **Hosting & Database**: Firebase for user authentication and data storage.
- **Deployment**: Hosted on Heroku.
- **Spotify API**: Used to fetch songs and save playlists to user accounts.

## Setup and Installation
1. **Clone the repository:**
   ```sh
   git clone https://github.com/DynoJ/bpm-playlist-generator.git
   cd bpm-playlist-generator
   ```
2. **Install dependencies:**
   ```sh
   npm install  # For frontend
   pip install -r requirements.txt  # For backend
   ```
3. **Set up environment variables:**
   - Create a `.env` file in the root directory.
   - Add your Spotify API credentials:
   ```sh
   CLIENT_ID=your_spotify_client_id
   CLIENT_SECRET=your_spotify_client_secret
   ```
   
4. **Run the development server:**
   ```sh
   npm start  # Start frontend
   flask run  # Start backend
   ```

## Usage
1. Open the web app and log in using your Spotify account.
2. Enter your preferred BPM range and generate a playlist.
3. View the suggested playlist and save it to your Spotify account.
4. Access your saved playlists directly from your Spotify library.

## License
This project is open-source and available under the **MIT License**.

