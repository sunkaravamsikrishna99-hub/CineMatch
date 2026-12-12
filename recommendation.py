
import pandas as pd
import numpy as np

from sklearn.metrics.pairwise import cosine_similarity
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import train_test_split


# Calculate similarity between users
def build_similarity(matrix, neighbors=20):

    values = matrix.to_numpy(dtype=np.float32)

    # Calculate each user's average rating
    user_means = matrix.replace(0, np.nan).mean(axis=1).fillna(0)

    # Center ratings around each user's average
    centered = matrix.sub(user_means, axis=0)
    centered = centered.where(matrix > 0, 0)

    similarity = cosine_similarity(
        centered.to_numpy(dtype=np.float32)
    )

    # Remove self-similarity
    np.fill_diagonal(similarity, 0)

    # Keep only the top positive similar users
    for i in range(len(similarity)):

        order = np.argsort(similarity[i])[::-1]
        keep = order[similarity[i][order] > 0][:neighbors]

        mask = np.ones(len(similarity), dtype=bool)
        mask[keep] = False

        similarity[i, mask] = 0

    return similarity


# Predict ratings for all users and movies


def predict_ratings(matrix, similarity):

    values = matrix.to_numpy(dtype=np.float32)

    # Calculate average rating for each user
    user_means = matrix.replace(0, np.nan).mean(axis=1).fillna(0)
    means = user_means.to_numpy(dtype=np.float32)

    # Center ratings around user averages
    rated = (values > 0).astype(np.float32)
    centered = values - means[:, np.newaxis]
    centered[values == 0] = 0

    # Calculate weighted rating deviations
    weighted_ratings = similarity @ centered

    # Calculate total similarity weights for rated movies
    rating_weights = similarity @ rated
    neighbor_counts = similarity.astype(bool).astype(np.float32) @ rated

    # Predict ratings
    predictions = np.divide(
        weighted_ratings,
        rating_weights,
        out=np.zeros_like(weighted_ratings),
        where=rating_weights > 0
    )
    # Reduce extreme prediction deviations
    predictions = predictions * 0.5

    # Add user's average rating
    predictions += means[:, np.newaxis]

    # Remove predictions without neighbor support
    #predictions[neighbor_counts < 3] = 0

    # Keep ratings within valid range
    predictions = np.clip(predictions, 0.5, 5.0)

    return predictions




# Generate movie recommendations
def recommend_movies(user_id):

    movies = pd.read_csv("movies.csv")
    ratings = pd.read_csv("ratings.csv")

    matrix = ratings.pivot_table(
        index="userId",
        columns="movieId",
        values="rating"
    ).fillna(0)

    if user_id not in matrix.index:
        return pd.DataFrame()

    similarity = build_similarity(matrix)

    predictions = predict_ratings(matrix, similarity)

    user_index = matrix.index.get_loc(user_id)

    scores = predictions[user_index].copy()

    # Remove already watched movies
    watched = matrix.iloc[user_index].to_numpy() > 0
    scores[watched] = -1

    # Select top 5 recommendations
    valid_indices = np.where(scores > 0)[0]

    if len(valid_indices) == 0:
        return pd.DataFrame()

    top_indices = valid_indices[
        np.argsort(scores[valid_indices])[::-1][:5]
    ]

    recommended_ids = matrix.columns[top_indices]

    result = pd.DataFrame({
        "movieId": recommended_ids,
        "Predicted Rating": np.clip(scores[top_indices], 0.5, 5.0)
    })

    result = result.merge(movies, on="movieId")

    return result[
        ["movieId", "title", "genre", "Predicted Rating"]
    ]


# Evaluate recommendation model
def evaluate_model():

    ratings = pd.read_csv("ratings.csv")

    train, test = train_test_split(
        ratings,
        test_size=0.25,
        random_state=42
    )

    matrix = train.pivot_table(
        index="userId",
        columns="movieId",
        values="rating"
    ).fillna(0)

    similarity = build_similarity(matrix)

    predictions = predict_ratings(matrix, similarity)

    user_map = {
        user: i for i, user in enumerate(matrix.index)
    }

    movie_map = {
        movie: i for i, movie in enumerate(matrix.columns)
    }

    test_users = test["userId"].map(user_map)
    test_movies = test["movieId"].map(movie_map)

    valid = test_users.notna() & test_movies.notna()

    test = test.loc[valid]

    user_indices = test_users.loc[valid].astype(int).to_numpy()
    movie_indices = test_movies.loc[valid].astype(int).to_numpy()

    actual = test["rating"].to_numpy()

    predicted = predictions[user_indices, movie_indices]
    predicted = np.clip(predicted, 0.5, 5.0)

    # Exclude predictions without similar-user rating support
    user_means = matrix.replace(0, np.nan).mean(axis=1).fillna(0)
    centered = matrix.sub(user_means, axis=0).where(matrix > 0, 0)

    rated = (matrix.to_numpy() > 0).astype(np.float32)
    rating_counts = similarity @ rated

    valid_predictions = (
        rating_counts[user_indices, movie_indices] > 0
    )

    if not np.any(valid_predictions):
        return None

    actual = actual[valid_predictions]
    predicted = predicted[valid_predictions]

    mae = mean_absolute_error(actual, predicted)
    rmse = np.sqrt(mean_squared_error(actual, predicted))

    return {
        "MAE": round(float(mae), 3),
        "RMSE": round(float(rmse), 3),
        "Tested Ratings": len(actual)
    }
