#!/bin/bash
# Runs on the web server after every upload. The upload never deletes, so pages taken off the site are deleted here.
# "Towns and tracts up close" was taken off in December 2026; the pages are still in the repo's history.
# To bring a page back, take its name off this list.
set -eu
cd "${SITE_DIR:-$HOME/redstonegis.com}/usa_lands"
rm -fv -- \
  de-tracts.html \
  firelands.html \
  ma-lots-athol.html \
  ma-lots-becket.html \
  ma-lots-lunenburg.html \
  ma-lots-westminster.html \
  ma-lots-williamstown.html \
  ma-lots.html \
  nh-lots-alexandria.html \
  nh-lots-andover.html \
  nh-lots-dublin.html \
  nh-lots-dummer.html \
  nh-lots-dunbarton.html \
  nh-lots-goffstown.html \
  nh-lots-henniker.html \
  nh-lots-mason.html \
  nh-lots-meredith.html \
  nh-lots-moultonborough.html \
  nh-lots-nelson.html \
  nh-lots-newdurham.html \
  nh-lots-rindge.html \
  nh-lots-salisbury.html \
  nh-lots-sanbornton.html \
  nh-lots-society.html \
  nh-lots-stoddard.html \
  nh-lots-sutton.html \
  nh-lots.html \
  nj-tracts-bergen.html \
  nj-tracts-newton.html \
  nj-tracts-somerset.html \
  nj-tracts.html \
  tx-trees-austin.html
