#!/usr/bin/env python3
"""Test script for the modern user API."""

import httpx
import asyncio


async def test_api():
    """Test the user API endpoints."""
    base_url = 'http://localhost:8080'

    async with httpx.AsyncClient() as client:
        print('Testing GET /users...')
        response = await client.get(f'{base_url}/users')
        print(f'Users: {response.json()}')

        print('\nTesting GET /users/1...')
        response = await client.get(f'{base_url}/users/1')
        print(f'User 1: {response.json()}')

        print('\nTesting POST /users...')
        new_user = {'name': 'Charlie Brown', 'email': 'charlie@example.com'}
        response = await client.post(f'{base_url}/users', json=new_user)
        print(f'Created user: {response.json()}')

        print('\nAPI tests completed!')


if __name__ == '__main__':
    asyncio.run(test_api())
