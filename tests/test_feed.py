"""HTTP integration checks with the project's real Django templates and ORM."""

from datetime import timedelta
from unittest.mock import patch

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone

from blog import views
from blog.models import Category, Comment, Location, Post

pytestmark = pytest.mark.django_db


@pytest.fixture
def make_post(user):
    category = Category.objects.create(title='Новости', slug='news')
    location = Location.objects.create(name='Саратов')
    yesterday = timezone.now() - timedelta(days=1)

    def create(number=1, published_at=yesterday):
        return Post.objects.create(
            title=f'Запись {number}', text='Текст', author=user,
            category=category, location=location, pub_date=published_at,
        )

    return create


@pytest.mark.parametrize('size', [1, 10])
def test_feed_query_count(client, make_post, django_assert_num_queries, size):
    for i in range(size):
        post = make_post(i)
        for j in range(i % 3):
            Comment.objects.create(post=post, author=post.author, text=str(j))

    # One count for pagination and one query for the complete set of cards.
    with django_assert_num_queries(2):
        response = client.get(reverse('blog:index'))
        cards = list(response.context['page_obj'])

    assert response.status_code == 200
    assert [card.comment_count for card in cards] == [
        i % 3 for i in reversed(range(size))
    ]


def test_equal_dates_do_not_repeat_posts_between_pages(client, make_post):
    posts = [make_post(i) for i in range(11)]
    newest_first = list(reversed(posts))
    url = reverse('blog:index')
    first = client.get(url).context['page_obj']
    second = client.get(url, {'page': 2}).context['page_obj']
    assert list(first) == newest_first[:10]
    assert list(second) == newest_first[10:]


def test_publication_boundary(client, user_client, make_post):
    release = timezone.now() + timedelta(days=1)
    post = make_post(published_at=release)
    detail = reverse('blog:post_detail', args=[post.pk])
    feed = reverse('blog:index')

    with patch('blog.views.timezone.now') as now:
        now.return_value = release - timedelta(seconds=1)
        assert user_client.get(detail).status_code == 200
        assert client.get(detail).status_code == 404
        assert not list(client.get(feed).context['page_obj'])

        now.return_value = release
        assert client.get(detail).status_code == 200
        assert list(client.get(feed).context['page_obj']) == [post]


def test_removed_category_preserves_author_access(
    client, user_client, make_post,
):
    post = make_post()
    post.category.delete()
    post.refresh_from_db()
    assert post.category_id is None
    detail = reverse('blog:post_detail', args=[post.pk])
    assert client.get(detail).status_code == 404
    assert user_client.get(detail).status_code == 200


def test_post_owner_cannot_change_another_users_comment(
    user_client, another_user, another_user_client, make_post,
):
    post = make_post()
    comment = Comment.objects.create(
        post=post, author=another_user, text='Исходный текст',
    )
    edit = reverse('blog:edit_comment', args=[post.pk, comment.pk])
    delete = reverse('blog:delete_comment', args=[post.pk, comment.pk])
    data = {'text': 'Новая версия'}

    assert user_client.post(edit, data).status_code == 302
    assert user_client.post(delete).status_code == 404
    comment.refresh_from_db()
    assert comment.text == 'Исходный текст'

    assert another_user_client.post(edit, data).status_code == 302
    comment.refresh_from_db()
    assert comment.text == data['text']
    assert another_user_client.post(delete).status_code == 302
    assert not Comment.objects.filter(pk=comment.pk).exists()


@pytest.mark.parametrize('size', [1, 10])
def test_lazy_vs_joined_feed(client, make_post, size):
    # The control keeps filtering, ordering, Count and templates unchanged.
    for i in range(size):
        post = make_post(i)
        Comment.objects.create(post=post, author=post.author, text=str(i))

    url = reverse('blog:index')
    control = views.post_list().select_related(None)
    with patch.object(views, 'post_list', return_value=control):
        with CaptureQueriesContext(connection) as lazy:
            reference = client.get(url)

    with CaptureQueriesContext(connection) as joined:
        actual = client.get(url)

    assert reference.status_code == actual.status_code == 200
    assert len(actual.context['page_obj']) == size
    assert reference.content == actual.content
    assert len(lazy) == 2 + 3 * size
    assert len(joined) == 2
    print(
        f'{connection.vendor} | posts {size} | lazy {len(lazy)} SQL | '
        f'select_related {len(joined)} SQL | identical HTML'
    )
