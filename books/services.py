import json
import os
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import HTTPError, URLError

def search_google_books(query):
    # BUSINESS LOGIC: Retrieve book information from Google Books API

    api_key = os.getenv('GOOGLE_BOOKS_API_KEY')

    if not api_key:
        raise ValueError('Google Books API key is not configured.')

    if not query.strip():
        return []

    params = urlencode({
        'q': query,
        'maxResults': 20,
        'key': api_key
    })

    url = f'https://www.googleapis.com/books/v1/volumes?{params}'

    try:
        with urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))

        books = []

        for item in data.get('items', []):
            volume = item.get('volumeInfo', {})

            # BUSINESS LOGIC: Extract useful book details
            books.append({
                'google_book_id': item.get('id'),
                'title': volume.get('title', 'Unknown Title'),
                'authors': volume.get('authors', []),
                'description': volume.get('description', ''),
                'publisher': volume.get('publisher', ''),
                'published_date': volume.get('publishedDate', ''),
                'page_count': volume.get('pageCount'),
                'categories': volume.get('categories', []),
                'thumbnail': volume.get('imageLinks', {}).get('thumbnail', ''),
                'isbn': [
                    identifier.get('identifier')
                    for identifier in volume.get('industryIdentifiers', [])
                ]
            })

        return books

    except HTTPError as error:
        raise Exception(f'Google Books API error: {error.code}')

    except URLError:
        raise Exception('Unable to connect to Google Books API.')
