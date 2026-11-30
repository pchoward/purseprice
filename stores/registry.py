"""Every store the scraper reads. Add a store's module here to turn it on."""

from stores import brahmin, dooney, ilovedooney, verabradley

STORES = (dooney.STORE, ilovedooney.STORE, verabradley.STORE, brahmin.STORE)
