#!/usr/bin/env python
"""Test script for the user API."""

import urllib2
import json


def test_api():
    """Test the user API endpoints."""
    base_url = 'http://localhost:8080'

    print 'Testing GET /users...'
    response = urllib2.urlopen(base_url + '/users')
    data = json.loads(response.read())
    print 'Users:', data

    print '\nTesting GET /users/1...'
    response = urllib2.urlopen(base_url + '/users/1')
    data = json.loads(response.read())
    print 'User 1:', data

    print '\nAPI tests completed!'


if __name__ == '__main__':
    test_api()
