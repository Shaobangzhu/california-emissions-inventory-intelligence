#!/bin/sh
psql --username ceii_dev --dbname ceii_dev --set ON_ERROR_STOP=1 <<'SQL'
\getenv pw TEST_PASSWORD
CREATE ROLE ceii_test LOGIN PASSWORD :'pw';
CREATE DATABASE ceii_test OWNER ceii_test;
SQL
