"""Every store the scraper reads. Add a store's module here to turn it on."""

from stores import dooney, ilovedooney, verabradley

STORES = (dooney.STORE, ilovedooney.STORE, verabradley.STORE)
