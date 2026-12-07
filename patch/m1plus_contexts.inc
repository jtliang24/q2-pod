/* M1 Plus: V2.1's own pages ringnav navigates, beside contexts.inc's V1.32 ones. In Knob: Navigation
 * the knob turns the volume on a page not listed (knob_nav_active). patch/contexts.inc includes this
 * by a macro, so build.py's check of its quoted names against V1.32's windows doesn't read it; the
 * payload's library_page stays there, where upstream's test/patch.py looks for every runtime page. */
/* System Setting's pages that V2.1 names its own: Date and time's menu and its Automatic Time Set
 * (V1.32's datetime_page and autotime_page), Screen Rotation, Theme, and the DSD, USB, USB volume
 * and CD ripping settings; the pickers open on their checked option. */
{ "typedatetime_page", CTX_FIXED, 0 },
{ "autosynctime_page", CTX_FIXED, CHOICE },
{ "screenrotate_page", CTX_FIXED, CHOICE },
{ "theme_page", CTX_FIXED, CHOICE },
{ "dsdmode_page", CTX_FIXED, CHOICE },
{ "usbset_page", CTX_FIXED, CHOICE },
{ "usbvolmode_page", CTX_FIXED, CHOICE },
{ "rippingset_page", CTX_FIXED, 0 },
{ "system_page", CTX_FIXED, 0 },
/* V2.1's own lists outside System Setting: View Queue's dialog, the Home editor, Recent and
 * Frequent's guide page, search and online search, and CD Ripper's two pages (roadmap U4, from the
 * polish pass). */
{ "playmore_dialog", CTX_DYNAMIC, 0 },
{ "homemenu_dialog", CTX_DYNAMIC, 0 },
{ "guide_page", CTX_DYNAMIC, 0 },
{ "search_page", CTX_DYNAMIC, 0 },
{ "onlinesearch_page", CTX_DYNAMIC, MORE }, /* online results: as the Tidal lists below */
{ "cdripper_page", CTX_DYNAMIC, 0 },
{ "searchcdripper_page", CTX_DYNAMIC, 0 },
/* Now Playing's queue (its queue button's playqueue_dialog), found on dev 8: the knob turned the volume there. */
{ "playqueue_dialog", CTX_DYNAMIC, 0 },
/* V2.1's own Tidal and HiFi store pages, as contexts.inc's V1.32 Tidal ones: the pages with a list,
 * and the dialogs whose buttons or rows are the list (Add to Collection or Playlist, Tidal's sort,
 * the store's Collect and Download). The login and logout pages have no list, so the knob keeps
 * the volume there, as on Tidal's login page. Their lists of results, collections and albums are
 * MORE (1.9.2's 69597214), keeping the hard ends they had: which of them fetch more at the end isn't
 * pinned in V2.1, and carrying over on one that does would hide its later rows. */
{ "tidal_main", CTX_DYNAMIC, 0 },
{ "tidal_my_collection", CTX_DYNAMIC, MORE },
{ "tidalcollection_class", CTX_DYNAMIC, MORE },
{ "tidal_top", CTX_DYNAMIC, MORE },
{ "tital_new", CTX_DYNAMIC, MORE },
{ "tidal_genres_page", CTX_DYNAMIC, MORE },
{ "tidal_playlists_page", CTX_DYNAMIC, MORE },
{ "tidal_artists_album", CTX_DYNAMIC, MORE },
{ "tidal_biography_page", CTX_DYNAMIC, 0 },
{ "tidal_description_page", CTX_DYNAMIC, 0 },
{ "tidal_more", CTX_DYNAMIC, 0 },
{ "tidal_playingmore_dialog", CTX_DYNAMIC, 0 },
{ "tidal_search_page", CTX_DYNAMIC, 0 },
{ "tidal_search_result", CTX_DYNAMIC, MORE },
{ "tida_search_all", CTX_DYNAMIC, MORE },
{ "tidal_add_dialog", CTX_DYNAMIC, BUTTONS },
{ "tidal_add_albums", CTX_DYNAMIC, BUTTONS },
{ "sortmode_dialog", CTX_DYNAMIC, BUTTONS }, /* Tidal's sort */
{ "hifimusic_page", CTX_DYNAMIC, 0 },
{ "my_collect_page", CTX_DYNAMIC, MORE },
{ "download_management_page", CTX_DYNAMIC, MORE },
{ "bought_Album_page", CTX_DYNAMIC, MORE },
{ "recommend_album_page", CTX_DYNAMIC, MORE },
{ "artist_menus_page", CTX_DYNAMIC, 0 },
{ "more_menus_page", CTX_DYNAMIC, 0 },
{ "introduction_page", CTX_DYNAMIC, 0 },
{ "member_page", CTX_DYNAMIC, 0 },
{ "vippackage_page", CTX_DYNAMIC, 0 },
{ "addpackage_page", CTX_DYNAMIC, 0 },
{ "serach_page", CTX_DYNAMIC, 0 },
{ "search_result_page", CTX_DYNAMIC, MORE },
{ "add_collect_dialong", CTX_DYNAMIC, BUTTONS },
