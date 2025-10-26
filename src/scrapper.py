from cache import cachier
from newspaper import Article

@cachier()
def scrap_article_content(url):
    """ Scrap article. Returns title and text """
    article = Article(url)
    article.download()
    article.parse()
    return article.title, article.text