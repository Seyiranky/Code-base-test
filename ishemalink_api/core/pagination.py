from rest_framework.pagination import PageNumberPagination, CursorPagination
from rest_framework.response import Response
from collections import OrderedDict

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'size'
    max_page_size = 100
    page_query_param = 'page'
    def get_paginated_response(self, data):
        return Response(OrderedDict([
            ('meta', OrderedDict([
                ('total_count', self.page.paginator.count),
                ('current_page', self.page.number),
                ('total_pages', self.page.paginator.num_pages),
                ('page_size', self.page_size),
                ('next_link', self.get_next_link()),
                ('previous_link', self.get_previous_link()),
            ])),
            ('data', data)
        ]))

class ShipmentCursorPagination(CursorPagination):
    page_size = 20
    page_size_query_param = 'size'
    max_page_size = 100
    ordering = '-created_at'
    cursor_query_param = 'cursor'
    def get_paginated_response(self, data):
        return Response(OrderedDict([
            ('meta', OrderedDict([
                ('next_cursor', self.get_next_link()),
                ('previous_cursor', self.get_previous_link()),
                ('page_size', self.page_size),
            ])),
            ('data', data)
        ]))

class LargeResultsSetPagination(PageNumberPagination):
    page_size = 50
    page_size_query_param = 'size'
    max_page_size = 200
    page_query_param = 'page'
    def get_paginated_response(self, data):
        return Response(OrderedDict([
            ('meta', OrderedDict([
                ('total_count', self.page.paginator.count),
                ('current_page', self.page.number),
                ('total_pages', self.page.paginator.num_pages),
                ('page_size', self.page_size),
                ('next_link', self.get_next_link()),
                ('previous_link', self.get_previous_link()),
            ])),
            ('data', data)
        ]))
