
import requests
import os
import re
import html
import streamlit as st
import pandas as pd

from recommendation import recommend_movies, evaluate_model
from PIL import Image, UnidentifiedImageError


# Page configuration
st.set_page_config(
    page_title="CineMatch - Movie Recommendations",
    page_icon="🎬",
    layout="wide"
)


# TMDB API Key
TMDB_API_KEY = st.secrets["TMDB_API_KEY"]


# Temporary TMDB API Test
if st.button("🧪 Test TMDB Connection"):

    try:
        response = requests.get(
            "https://api.themoviedb.org/3/search/movie",
            params={
                "api_key": TMDB_API_KEY,
                "query": "Toy Story"
            },
            timeout=20
        )

        st.write("HTTP Status:", response.status_code)

        if response.status_code == 200:
            data = response.json()
            results = data.get("results", [])

            st.success("TMDB API Connected!")

            st.write("Movies found:", len(results))

            if results:
                st.write("Test movie:", results[0]["title"])
                st.write("Poster path:", results[0].get("poster_path"))

        else:
            st.error("TMDB API request failed.")
            st.write(response.text[:500])

    except requests.RequestException as error:
        st.error(f"Connection error: {error}")


# TMDB movie search


@st.cache_data(show_spinner=False)


@st.cache_data(show_spinner=False)
def search_tmdb_movie(title, api_key):
    match = re.search(r"\((\d{4})\)$", title)
    year = match.group(1) if match else None

    clean_title = re.sub(r"\s*\(\d{4}\)$", "", title).strip()

    params = {
        "api_key": api_key,
        "query": clean_title
    }

    if year:
        params["year"] = year

    try:
        response = requests.get(
            "https://api.themoviedb.org/3/search/movie",
            params=params,
            timeout=20
        )

        print("TMDB STATUS:", response.status_code)
        response.raise_for_status()

        results = response.json().get("results", [])

        print("TMDB RESULTS:", len(results))

        normalized_title = re.sub(
            r"[^a-z0-9]", "", clean_title.lower()
        )

        exact_matches = [
            movie for movie in results
            if re.sub(
                r"[^a-z0-9]", "",
                movie.get("title", "").lower()
            ) == normalized_title
        ]

        selected_movie = None

        for movie in exact_matches:
            release_date = movie.get("release_date", "")

            if year and release_date.startswith(year):
                selected_movie = movie
                break

        if selected_movie is None and exact_matches:
            selected_movie = exact_matches[0]

        if selected_movie is None:
            selected_movie = next(
                (movie for movie in results if movie.get("poster_path")),
                None
            )

        if selected_movie:
            return {
                "poster_path": selected_movie.get("poster_path"),
                "release_date": selected_movie.get("release_date"),
                "rating": selected_movie.get("vote_average"),
                "overview": selected_movie.get("overview")
            }

    except requests.RequestException as error:
        print("TMDB ERROR:", error)

    return None




# Download and cache movie posters

def get_movie_poster(movie_id, title):

    os.makedirs("posters", exist_ok=True)

    poster_file = os.path.join("posters", f"{movie_id}.jpg")

    # Check existing poster
    if os.path.isfile(poster_file):
        try:
            with Image.open(poster_file) as img:
                img.verify()

            return poster_file, None

        except (UnidentifiedImageError, OSError):
            os.remove(poster_file)

    # Search movie in TMDB
    movie_details = search_tmdb_movie(title, TMDB_API_KEY)

    if not movie_details:
        print("MOVIE NOT FOUND:", title)
        return None, None

    poster_path = movie_details.get("poster_path")

    if not poster_path:
        print("POSTER PATH MISSING:", title)
        return None, movie_details

    image_url = f"https://image.tmdb.org/t/p/w500{poster_path}"

    try:
        response = requests.get(image_url, timeout=20)

        print("IMAGE STATUS:", response.status_code)

        response.raise_for_status()

        with open(poster_file, "wb") as file:
            file.write(response.content)

        with Image.open(poster_file) as img:
            img.verify()

        print("POSTER DOWNLOADED:", title)

        return poster_file, movie_details

    except (requests.RequestException, UnidentifiedImageError, OSError) as error:
        print("POSTER DOWNLOAD ERROR:", title, error)

        if os.path.exists(poster_file):
            os.remove(poster_file)

        return None, movie_details




    
  
    

# Custom CSS
st.markdown("""
<style>

.stApp {
    background-color: #101014;
    color: white;
}

h1, h2, h3 {
    color: white !important;
}

p, label {
    color: #dddddd;
}

[data-testid="stSidebar"] {
    background-color: #191923;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label {
    color: white !important;
}

div[data-testid="stAlert"] {
    background-color: #292938;
    border: 1px solid #45455a;
    color: white;
}

div[data-testid="stAlert"] p {
    color: white !important;
}

.movie-card {
    background: linear-gradient(145deg, #292938, #171720);
    padding: 18px;
    border-radius: 14px;
    border: 1px solid #383849;
    margin-bottom: 12px;
    min-height: 185px;
}

/* Remove top white space */
[data-testid="stHeader"] {
    background: #0e0e12;
}

[data-testid="stAppViewContainer"] .main .block-container {
    padding-top: 1rem;
}

/* Reduce sidebar width */
[data-testid="stSidebar"] {
    min-width: 220px;
    max-width: 220px;
}

.movie-title {
    font-size: 19px;
    font-weight: bold;
    color: white;
    margin-top: 8px;
}

.movie-genre {
    color: #bbbbcc;
    font-size: 14px;
}

.rating {
    color: #ffc107;
    font-size: 17px;
    font-weight: bold;
}

.rank {
    color: #ff737b;
    font-size: 14px;
    font-weight: bold;
}

.reason {
    color: #bbbbcc;
    font-size: 13px;
}

.poster-placeholder {
    height: 230px;
    background: linear-gradient(145deg, #292938, #171720);
    border: 1px solid #45455a;
    border-radius: 12px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    color: #bbbbcc;
    font-size: 17px;
    text-align: center;
}

div.stButton > button {
    background-color: #e50914;
    color: white;
    border-radius: 8px;
    border: none;
    font-weight: bold;
}

div.stButton > button:hover {
    background-color: #b80710;
    color: white;
}

</style>
""", unsafe_allow_html=True)


# Load datasets
movies = pd.read_csv("movies.csv")
ratings = pd.read_csv("ratings.csv")

# Load additional TMDB movie catalogue
extra_movies = pd.read_csv(
    "extra_movies.csv",
    dtype={"movieId": str}
)

# Convert release dates
extra_movies["release_date"] = pd.to_datetime(
    extra_movies["release_date"],
    errors="coerce"
)

# Exclude movies with future release dates
today = pd.Timestamp.today().normalize()

extra_movies = extra_movies[
    extra_movies["release_date"].isna()
    | (extra_movies["release_date"] <= today)
].copy()

# Sort by popularity
extra_movies = extra_movies.sort_values(
    by="popularity",
    ascending=False
)


# Session state
if "recommendations" not in st.session_state:
    st.session_state.recommendations = pd.DataFrame()

if "recommendations_user" not in st.session_state:
    st.session_state.recommendations_user = None


# Header
st.title("🎬 CineMatch")

st.image(
    "posters/cinematch.jpg",
    width=450
)

st.subheader("Discover movies you'll love!")

st.write(
    "Personalized movie recommendations based on "
    "your viewing history."
)

st.divider()


# Sidebar
st.sidebar.title("🎥 CineMatch")

st.sidebar.write(
    "Your Personal Movie Assistant"
)

user_id = st.sidebar.selectbox(
    "Select User",
    sorted(ratings["userId"].unique())
)

genres = ["All"] + sorted(
    movies["genre"].dropna().unique().tolist()
)

selected_genre = st.sidebar.selectbox(
    "Filter by Genre",
    genres
)

st.sidebar.divider()

st.sidebar.subheader("🌍 Explore Movie Industries")

industries = [
    "All Movies",
    "Telugu",
    "Hindi",
    "Tamil",
    "Kannada",
    "Malayalam",
    "Marvel",
    "Hollywood"
]

selected_industry = st.sidebar.selectbox(
    "Select Movie Industry",
    industries
)

# User statistics
user_ratings = ratings[
    ratings["userId"] == user_id
]

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Movies Watched",
        len(user_ratings)
    )

with col2:
    st.metric(
        "Average Rating",
        round(user_ratings["rating"].mean(), 1)
    )

with col3:
    st.metric(
        "Available Movies",
        len(movies) + extra_movies["movieId"].nunique()
    )

st.divider()


# Viewing history
st.header("📺 Your Viewing History")

history = user_ratings.merge(
    movies,
    on="movieId"
)

if history.empty:

    st.info(
        "No viewing history available."
    )

else:

    for _, movie in history.iterrows():

        st.write(
            f"🎬 **{movie['title']}** | "
            f"{movie['genre']} | "
            f"⭐ {movie['rating']}/5"
        )

st.divider()


# Movie recommendations
st.header("✨ Recommended For You")

st.write(
    "Discover movies liked by users with viewing "
    "patterns similar to yours."
)


if st.button("🔍 Generate Recommendations"):

    with st.spinner(
        "Finding movies for you..."
    ):

        result = recommend_movies(user_id)

        st.session_state.recommendations = result

        st.session_state.recommendations_user = user_id


# Display recommendations
if st.session_state.recommendations_user == user_id:

    result = st.session_state.recommendations.copy()

    if result.empty:

        st.warning(
            "No recommendations available."
        )

    else:

        # Apply genre filter
        if selected_genre != "All":

            result = result[
                result["genre"] == selected_genre
            ]

        result = result.head(5)

        if result.empty:

            st.info(
                "No recommendations found for this genre "
                "among the current top five results. "
                "Try another genre or select All."
            )

        else:

            st.success(
                f"Found {len(result)} recommendations for you!"
            )

            columns = st.columns(3)

            for i, (_, movie) in enumerate(
                result.iterrows()
            ):

                with columns[i % 3]:

                    title = str(movie["title"])

                    safe_title = html.escape(title)

                    safe_genre = html.escape(
                        str(movie["genre"])
                    )

                    # Automatically fetch TMDB poster
                    with st.spinner(
                        f"Loading {title} poster..."
                    ):

                        poster_path, movie_details = get_movie_poster(
                            int(movie["movieId"]),
                            title
                        )
                    if not poster_path:
                        st.warning(f"Poster not found for: {title}")
                    # Display poster
                    if (
                        poster_path
                        and os.path.isfile(poster_path)
                    ):

                        try:

                            with Image.open(poster_path) as img:
                                img.verify()

                            with Image.open(poster_path) as img:

                                st.image(
                                    img.copy(),
                                    width=180
                                )

                        except (
                            UnidentifiedImageError,
                            OSError
                        ):

                            st.markdown("""
                            <div class="poster-placeholder">
                                🎬<br><br>Poster unavailable
                            </div>
                            """, unsafe_allow_html=True)

                    else:

                        st.markdown("""
                        <div class="poster-placeholder">
                            🎬<br><br>Movie Poster<br><br>
                            <small>CineMatch</small>
                        </div>
                        """, unsafe_allow_html=True)


                    # Recommendation ranking
                    st.markdown(
                        f'<div class="rank">🏆 '
                        f'RECOMMENDATION #{i + 1}</div>',
                        unsafe_allow_html=True
                    )


                    # Movie title
                    st.markdown(
                        f'<div class="movie-title">'
                        f'{safe_title}</div>',
                        unsafe_allow_html=True
                    )


                    # Genre
                    st.markdown(
                        f'<div class="movie-genre">'
                        f'Genre: {safe_genre}</div>',
                        unsafe_allow_html=True
                    )
                    
                    # TMDB movie details
                    if movie_details:

                        release_date = movie_details.get("release_date") or "Unknown"
                        release_year = (
                            release_date[:4]
                            if len(release_date) >= 4
                            else "Unknown"
                        )

                        tmdb_rating = movie_details.get("rating")

                        overview = movie_details.get("overview") or "No overview available."

                        st.write(f"📅 Release Year: {release_year}")

                        if tmdb_rating is not None:
                            st.write(f"⭐ TMDB Rating: {tmdb_rating:.1f}/10")

                        with st.expander("📖 Movie Storyline"):
                            st.write(overview)


                    # Predicted rating
                    rating = float(
                        movie["Predicted Rating"]
                    )

                    rating = max(
                        0,
                        min(5, rating)
                    )

                    full_stars = int(rating)

                    stars = (
                        "★" * full_stars
                        + "☆" * (5 - full_stars)
                    )

                    st.markdown(
                        f'<div class="rating">'
                        f'{stars} {rating:.2f}/5</div>',
                        unsafe_allow_html=True
                    )


                    # Recommendation explanation
                    st.markdown(
                        '<div class="reason">'
                        'Recommended based on ratings '
                        'from users with similar interests.'
                        '</div>',
                        unsafe_allow_html=True
                    )

                    st.write("")


else:

    st.info(
        "Select a user and click Generate Recommendations "
        "to discover movies."
    )


st.divider()


# Industry-Based Movie Discovery

st.header("🌎 Explore Movies by Industry")

st.write(
    "Discover popular movies from different film industries "
    "around the world."
)

# Filter movies based on selected industry
if selected_industry == "All Movies":

    industry_movies = extra_movies.copy()

    # Give Marvel classification priority
    industry_movies["priority"] = (
        industry_movies["industry"] == "Marvel"
    ).astype(int)

    industry_movies = industry_movies.sort_values(
        by=["priority", "popularity"],
        ascending=[False, False]
    )

    # Remove duplicate movies in All Movies
    industry_movies = industry_movies.drop_duplicates(
        subset=["movieId"],
        keep="first"
    )

else:

    industry_movies = extra_movies[
        extra_movies["industry"] == selected_industry
    ].copy()

# Sort by popularity
industry_movies = industry_movies.sort_values(
    by="popularity",
    ascending=False
)

st.subheader(
    f"🎬 Popular {selected_industry} Movies"
)

if industry_movies.empty:

    st.info(
        "No movies available in this category."
    )

else:

    st.success(
        f"{len(industry_movies)} movies available."
    )

    # Pagination
    page_size = 9

    total_movies = len(industry_movies)

    total_pages = (
        total_movies + page_size - 1
    ) // page_size

    if total_pages > 1:

        selected_page = st.selectbox(
            "Select Page",
            range(1, total_pages + 1),
            key=f"industry_movie_page_{selected_industry}"
        )

    else:

        selected_page = 1

    start_index = (
        selected_page - 1
    ) * page_size

    end_index = start_index + page_size

    displayed_movies = industry_movies.iloc[
        start_index:end_index
    ]

    columns = st.columns(3)

    for i, (_, movie) in enumerate(
        displayed_movies.iterrows()
    ):

        with columns[i % 3]:

            title = str(movie["title"])

            safe_title = html.escape(title)

            # Display TMDB poster
            poster_path = movie.get("poster_path")

            poster_displayed = False

            if (
                pd.notna(poster_path)
                and str(poster_path).strip()
            ):

                image_url = (
                    "https://image.tmdb.org/t/p/w500"
                    + str(poster_path).strip()
                )

                try:

                    from io import BytesIO

                    response = requests.get(
                        image_url,
                        headers={"User-Agent": "Mozilla/5.0"},
                        timeout=15
                    )

                    response.raise_for_status()

                    image_bytes = response.content

                    with Image.open(
                        BytesIO(image_bytes)
                    ) as img:
                        img.verify()

                    with Image.open(
                        BytesIO(image_bytes)
                    ) as img:

                        st.image(
                            img.copy(),
                            width=180
                        )

                    poster_displayed = True

                except (
                    requests.RequestException,
                    UnidentifiedImageError,
                    OSError
                ):

                    poster_displayed = False

            if not poster_displayed:

                st.markdown("""
                <div class="poster-placeholder">
                    🎬<br><br>Poster unavailable
                </div>
                """, unsafe_allow_html=True)

            # Movie title
            st.markdown(
                f'<div class="movie-title">'
                f'{safe_title}</div>',
                unsafe_allow_html=True
            )

            # Industry
            st.write(
                f"🎥 Industry: {movie['industry']}"
            )

            # Release year
            release_date = movie["release_date"]

            if pd.notna(release_date):

                st.write(
                    f"📅 Release Year: "
                    f"{release_date.year}"
                )

            else:

                st.write(
                    "📅 Release Year: Unknown"
                )

            # TMDB rating
            tmdb_rating = movie["vote_average"]

            if (
                pd.notna(tmdb_rating)
                and tmdb_rating > 0
            ):

                st.write(
                    f"⭐ TMDB Rating: "
                    f"{tmdb_rating:.1f}/10"
                )

            else:

                st.write(
                    "⭐ TMDB Rating: Not available"
                )

            st.caption(
                "Popular movie discovery"
            )

            st.write("")


# Model Evaluation
st.header("📊 Model Evaluation")

st.write(
    "Evaluation of the recommendation algorithm using "
    "Mean Absolute Error (MAE) and "
    "Root Mean Squared Error (RMSE)."
)


if st.button("📈 Evaluate Model"):

    with st.spinner(
        "Evaluating recommendation model..."
    ):

        evaluation = evaluate_model()

    if evaluation is None:

        st.warning(
            "Not enough test data to evaluate the model."
        )

    else:

        eval_col1, eval_col2, eval_col3 = st.columns(3)

        with eval_col1:

            st.metric(
                "MAE",
                evaluation["MAE"]
            )

        with eval_col2:

            st.metric(
                "RMSE",
                evaluation["RMSE"]
            )

        with eval_col3:

            st.metric(
                "Tested Ratings",
                evaluation["Tested Ratings"]
            )

        st.info(
            "Lower MAE and RMSE values indicate smaller "
            "prediction errors. Results depend on the dataset."
        )


st.divider()


# Footer
st.markdown(
    "<center>🎬 CineMatch | "
    "AI Movie Recommendation System</center>",
    unsafe_allow_html=True
)

st.caption(
    "This product uses the TMDB API but is not endorsed "
    "or certified by TMDB."
)
