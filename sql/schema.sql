-- Generated from the tables in the code. Do not edit by hand.

CREATE TABLE collections (
	collection_id INTEGER NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	PRIMARY KEY (collection_id)
);

CREATE TABLE companies (
	company_id INTEGER NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	PRIMARY KEY (company_id)
);

CREATE TABLE genres (
	genre_id INTEGER NOT NULL, 
	name VARCHAR(64) NOT NULL, 
	PRIMARY KEY (genre_id), 
	UNIQUE (name)
);

CREATE TABLE keywords (
	keyword_id INTEGER NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	PRIMARY KEY (keyword_id)
);

CREATE TABLE people (
	person_id INTEGER NOT NULL, 
	name VARCHAR(255) NOT NULL, 
	gender SMALLINT, 
	PRIMARY KEY (person_id)
);

CREATE TABLE users (
	user_id INTEGER NOT NULL, 
	rating_count INTEGER NOT NULL, 
	rating_sum NUMERIC(12, 1) NOT NULL, 
	location POINT SRID 4326 NOT NULL, 
	PRIMARY KEY (user_id), 
	CONSTRAINT users_rating_count_positive CHECK (rating_count >= 0)
);

CREATE TABLE movies (
	movie_id INTEGER NOT NULL, 
	movielens_id INTEGER, 
	imdb_id VARCHAR(16), 
	collection_id INTEGER, 
	title VARCHAR(255) NOT NULL, 
	original_title VARCHAR(255), 
	original_language VARCHAR(8), 
	release_date DATE, 
	status VARCHAR(32), 
	runtime INTEGER, 
	budget BIGINT, 
	revenue BIGINT, 
	overview TEXT, 
	tagline VARCHAR(512), 
	homepage VARCHAR(512), 
	poster_path VARCHAR(64), 
	adult BOOL, 
	tmdb_vote_average DOUBLE, 
	tmdb_vote_count INTEGER, 
	tmdb_popularity DOUBLE, 
	rating_count INTEGER NOT NULL, 
	rating_sum NUMERIC(12, 1) NOT NULL, 
	PRIMARY KEY (movie_id), 
	CONSTRAINT movies_rating_count_positive CHECK (rating_count >= 0), 
	UNIQUE (movielens_id), 
	UNIQUE (imdb_id), 
	FOREIGN KEY(collection_id) REFERENCES collections (collection_id) ON DELETE RESTRICT
);

CREATE TABLE cast_credits (
	credit_id CHAR(24) NOT NULL, 
	movie_id INTEGER NOT NULL, 
	person_id INTEGER NOT NULL, 
	character_name VARCHAR(512) NOT NULL, 
	cast_order INTEGER NOT NULL, 
	PRIMARY KEY (credit_id), 
	FOREIGN KEY(movie_id) REFERENCES movies (movie_id) ON DELETE RESTRICT, 
	FOREIGN KEY(person_id) REFERENCES people (person_id) ON DELETE RESTRICT
);

CREATE TABLE crew_credits (
	credit_id CHAR(24) NOT NULL, 
	movie_id INTEGER NOT NULL, 
	person_id INTEGER NOT NULL, 
	department VARCHAR(64) NOT NULL, 
	job VARCHAR(128) NOT NULL, 
	PRIMARY KEY (credit_id), 
	FOREIGN KEY(movie_id) REFERENCES movies (movie_id) ON DELETE RESTRICT, 
	FOREIGN KEY(person_id) REFERENCES people (person_id) ON DELETE RESTRICT
);

CREATE TABLE movie_companies (
	movie_id INTEGER NOT NULL, 
	company_id INTEGER NOT NULL, 
	PRIMARY KEY (movie_id, company_id), 
	FOREIGN KEY(movie_id) REFERENCES movies (movie_id) ON DELETE RESTRICT, 
	FOREIGN KEY(company_id) REFERENCES companies (company_id) ON DELETE RESTRICT
);

CREATE TABLE movie_genres (
	movie_id INTEGER NOT NULL, 
	genre_id INTEGER NOT NULL, 
	PRIMARY KEY (movie_id, genre_id), 
	FOREIGN KEY(movie_id) REFERENCES movies (movie_id) ON DELETE RESTRICT, 
	FOREIGN KEY(genre_id) REFERENCES genres (genre_id) ON DELETE RESTRICT
);

CREATE TABLE movie_keywords (
	movie_id INTEGER NOT NULL, 
	keyword_id INTEGER NOT NULL, 
	PRIMARY KEY (movie_id, keyword_id), 
	FOREIGN KEY(movie_id) REFERENCES movies (movie_id) ON DELETE RESTRICT, 
	FOREIGN KEY(keyword_id) REFERENCES keywords (keyword_id) ON DELETE RESTRICT
);

CREATE TABLE ratings (
	user_id INTEGER NOT NULL, 
	movie_id INTEGER NOT NULL, 
	rating NUMERIC(2, 1) NOT NULL, 
	rated_at DATETIME NOT NULL, 
	PRIMARY KEY (user_id, movie_id), 
	CONSTRAINT ratings_half_steps CHECK (rating BETWEEN 0.5 AND 5 AND MOD(rating * 2, 1) = 0), 
	FOREIGN KEY(user_id) REFERENCES users (user_id) ON DELETE CASCADE, 
	FOREIGN KEY(movie_id) REFERENCES movies (movie_id) ON DELETE RESTRICT
);
