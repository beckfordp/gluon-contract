--
-- PostgreSQL database dump
--

\restrict 9dimPYu5KTKdlub0gf9WfNicFaUawFHMUqSu7IdSiEtazdYcegTlIHmLxWMxQDt

-- Dumped from database version 16.15
-- Dumped by pg_dump version 16.15

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Data for Name: flyway_schema_history; Type: TABLE DATA; Schema: public; Owner: inventory
--

INSERT INTO public.flyway_schema_history VALUES (1, '1', 'create inventory table', 'SQL', 'V1__create_inventory_table.sql', -1121394049, 'inventory', '2026-11-16 19:30:49.922743', 426, true);
INSERT INTO public.flyway_schema_history VALUES (2, '2', 'add inventory sku unique constraint', 'SQL', 'V2__add_inventory_sku_unique_constraint.sql', 1099666396, 'inventory', '2026-11-16 19:30:51.582543', 178, true);
INSERT INTO public.flyway_schema_history VALUES (3, '3', 'create outbox events', 'SQL', 'V3__create_outbox_events.sql', -2010556414, 'inventory', '2026-11-16 19:30:52.231357', 223, true);
INSERT INTO public.flyway_schema_history VALUES (4, '4', 'create order reservations', 'SQL', 'V4__create_order_reservations.sql', -92899018, 'inventory', '2026-11-16 19:30:53.045241', 145, true);
INSERT INTO public.flyway_schema_history VALUES (5, '5', 'drop outbox events', 'SQL', 'V5__drop_outbox_events.sql', 1135086270, 'inventory', '2026-11-16 19:30:53.489771', 43, true);
INSERT INTO public.flyway_schema_history VALUES (6, '6', 'add shipped reservation status', 'SQL', 'V6__add_shipped_reservation_status.sql', -1470352149, 'inventory', '2026-11-16 19:30:53.866956', 304, true);
INSERT INTO public.flyway_schema_history VALUES (7, '7', 'extend inventory reconciliation', 'SQL', 'V7__extend_inventory_reconciliation.sql', 1256057000, 'inventory', '2026-11-16 19:30:54.443101', 326, true);
INSERT INTO public.flyway_schema_history VALUES (8, '8', 'inventory quantities nonnegative', 'SQL', 'V8__inventory_quantities_nonnegative.sql', 691143841, 'inventory', '2026-11-16 19:30:55.194105', 72, true);


--
-- Data for Name: inventory; Type: TABLE DATA; Schema: public; Owner: inventory
--

INSERT INTO public.inventory VALUES ('1f769c2b-5381-4cbb-b885-fd4215bcbb74', 'watch-rolex-submariner', 10, 0, '2026-11-19 22:22:30.629789+00', '2026-11-19 22:22:30.629789+00');
INSERT INTO public.inventory VALUES ('e3f3d6ea-da10-4ae9-8137-3285a839c2f3', 'watch-omega-speedmaster', 10, 0, '2026-11-19 22:22:30.716649+00', '2026-11-19 22:22:30.716649+00');
INSERT INTO public.inventory VALUES ('54e7cc65-5e07-473c-84fa-34f53d3dc92a', 'watch-patek-nautilus', 10, 0, '2026-11-19 22:22:30.801249+00', '2026-11-19 22:22:30.801249+00');
INSERT INTO public.inventory VALUES ('5a4e0a4b-7e09-46df-940f-ce49b900dfef', 'watch-tagheuer-carrera', 10, 0, '2026-11-19 22:22:30.96883+00', '2026-11-19 22:22:30.96883+00');
INSERT INTO public.inventory VALUES ('3c6da8df-2e71-4370-b4f3-5234d66845e0', 'watch-breitling-navitimer', 10, 0, '2026-11-19 22:22:31.063809+00', '2026-11-19 22:22:31.063809+00');
INSERT INTO public.inventory VALUES ('f26d05c6-c67b-4b67-a673-ae060fec52f1', 'watch-iwc-portugieser', 10, 0, '2026-11-19 22:22:31.160791+00', '2026-11-19 22:22:31.160791+00');
INSERT INTO public.inventory VALUES ('7e422747-4129-4535-8bf1-576ab5d278d2', 'watch-cartier-santos', 10, 0, '2026-11-19 22:22:31.242235+00', '2026-11-19 22:22:31.242235+00');
INSERT INTO public.inventory VALUES ('42389d2a-8e26-4d29-9a34-3d8b9122e9f1', 'watch-jlc-reverso', 10, 0, '2026-11-19 22:22:31.32459+00', '2026-11-19 22:22:31.32459+00');
INSERT INTO public.inventory VALUES ('87c7b18d-15b0-447f-be6d-c4b10515b50d', 'watch-vc-overseas', 10, 0, '2026-11-19 22:22:31.406194+00', '2026-11-19 22:22:31.406194+00');
INSERT INTO public.inventory VALUES ('13ab28f3-6563-4c0b-bd5d-18d5f58d9127', 'watch-rolex-daytona', 10, 0, '2026-11-19 22:22:31.485394+00', '2026-11-19 22:22:31.485394+00');
INSERT INTO public.inventory VALUES ('2fd1c3ac-6846-4508-ae18-69c7379bd769', 'watch-rolex-gmt-master-ii', 10, 0, '2026-11-19 22:22:31.56223+00', '2026-11-19 22:22:31.56223+00');
INSERT INTO public.inventory VALUES ('af50c21c-ba8d-4f25-b6b9-c557a3db78ae', 'watch-omega-seamaster-diver-300m', 10, 0, '2026-11-19 22:22:31.64097+00', '2026-11-19 22:22:31.64097+00');
INSERT INTO public.inventory VALUES ('280bac2c-e295-4ac1-af63-3ed5531013e0', 'watch-omega-constellation', 10, 0, '2026-11-19 22:22:31.720691+00', '2026-11-19 22:22:31.720691+00');
INSERT INTO public.inventory VALUES ('b5da178a-bc45-4e26-b6aa-fbcf7933d393', 'watch-patek-calatrava', 10, 0, '2026-11-19 22:22:31.796547+00', '2026-11-19 22:22:31.796547+00');
INSERT INTO public.inventory VALUES ('1cf78f0d-be87-4b2a-9e64-234148068e78', 'watch-patek-aquanaut', 10, 0, '2026-11-19 22:22:31.881991+00', '2026-11-19 22:22:31.881991+00');
INSERT INTO public.inventory VALUES ('ea7173bd-7ead-467e-af53-c662562ddc4c', 'watch-ap-royal-oak-offshore', 10, 0, '2026-11-19 22:22:32.046894+00', '2026-11-19 22:22:32.046894+00');
INSERT INTO public.inventory VALUES ('a38aabdb-51e7-4cd2-b862-223cf3ebc396', 'watch-tagheuer-monaco', 10, 0, '2026-11-19 22:22:32.1354+00', '2026-11-19 22:22:32.1354+00');
INSERT INTO public.inventory VALUES ('f4c05733-634d-4aa6-910c-ce9ff3339f34', 'watch-tagheuer-aquaracer', 10, 0, '2026-11-19 22:22:32.211258+00', '2026-11-19 22:22:32.211258+00');
INSERT INTO public.inventory VALUES ('59c651cf-3911-4ac5-8e52-a784f729f427', 'watch-breitling-superocean', 10, 0, '2026-11-19 22:22:32.28834+00', '2026-11-19 22:22:32.28834+00');
INSERT INTO public.inventory VALUES ('f597cc0e-f422-4375-815f-a159716c983a', 'watch-breitling-chronomat', 10, 0, '2026-11-19 22:22:32.361329+00', '2026-11-19 22:22:32.361329+00');
INSERT INTO public.inventory VALUES ('f0f3cc4f-2988-495c-84df-c185b56ed25b', 'watch-iwc-pilots-mark-xx', 10, 0, '2026-11-19 22:22:32.435828+00', '2026-11-19 22:22:32.435828+00');
INSERT INTO public.inventory VALUES ('39d2d2c7-52f1-4ba2-9c7b-2db84a4e3bf3', 'watch-iwc-ingenieur', 10, 0, '2026-11-19 22:22:32.517991+00', '2026-11-19 22:22:32.517991+00');
INSERT INTO public.inventory VALUES ('b3e0f9d6-6ea9-4dd0-9887-435a5b950835', 'watch-cartier-tank', 10, 0, '2026-11-19 22:22:32.595518+00', '2026-11-19 22:22:32.595518+00');
INSERT INTO public.inventory VALUES ('302ea706-a0bf-4eb7-a2ae-daabd56212a4', 'watch-cartier-ballon-bleu', 10, 0, '2026-11-19 22:22:32.677204+00', '2026-11-19 22:22:32.677204+00');
INSERT INTO public.inventory VALUES ('3ac78816-5545-4749-9009-2cb09ccdf18e', 'watch-jlc-master-control', 10, 0, '2026-11-19 22:22:32.765081+00', '2026-11-19 22:22:32.765081+00');
INSERT INTO public.inventory VALUES ('b765423a-44b2-4b83-bf3b-bf1da737f9ec', 'watch-jlc-polaris', 10, 0, '2026-11-19 22:22:32.842097+00', '2026-11-19 22:22:32.842097+00');
INSERT INTO public.inventory VALUES ('7c00134d-26ca-45f8-beca-a4002ed93f29', 'watch-vc-patrimony', 10, 0, '2026-11-19 22:22:32.917159+00', '2026-11-19 22:22:32.917159+00');
INSERT INTO public.inventory VALUES ('077c54f1-e9cc-4972-b5d3-bebda3092cd1', 'watch-vc-fiftysix', 10, 0, '2026-11-19 22:22:33.015649+00', '2026-11-19 22:22:33.015649+00');
INSERT INTO public.inventory VALUES ('7a8cc6a4-26ed-4290-a04f-51487197034d', 'watch-panerai-luminor', 10, 0, '2026-11-19 22:22:33.087081+00', '2026-11-19 22:22:33.087081+00');
INSERT INTO public.inventory VALUES ('472dabf3-e129-499a-923c-98a2be102bd9', 'watch-panerai-radiomir', 10, 0, '2026-11-19 22:22:33.160671+00', '2026-11-19 22:22:33.160671+00');
INSERT INTO public.inventory VALUES ('c9d3cee7-0261-4748-943b-53a00fbe20de', 'watch-hublot-big-bang', 10, 0, '2026-11-19 22:22:33.236858+00', '2026-11-19 22:22:33.236858+00');
INSERT INTO public.inventory VALUES ('96c85f57-a512-42d6-8260-e8e7fef94b20', 'watch-hublot-classic-fusion', 10, 0, '2026-11-19 22:22:33.318697+00', '2026-11-19 22:22:33.318697+00');
INSERT INTO public.inventory VALUES ('9415b017-0e6c-4a26-9ccf-a2d1eafda74a', 'watch-zenith-chronomaster', 10, 0, '2026-11-19 22:22:33.400602+00', '2026-11-19 22:22:33.400602+00');
INSERT INTO public.inventory VALUES ('e51f456f-0eeb-4f36-a569-25a187bfbf04', 'watch-zenith-defy', 10, 0, '2026-11-19 22:22:33.485528+00', '2026-11-19 22:22:33.485528+00');
INSERT INTO public.inventory VALUES ('e6c01708-0799-4b7c-b5f0-22e9c2e6eac4', 'watch-breguet-classique', 10, 0, '2026-11-19 22:22:33.563971+00', '2026-11-19 22:22:33.563971+00');
INSERT INTO public.inventory VALUES ('57f15ed5-d22a-4bab-9173-549f5852e6e9', 'watch-breguet-marine', 10, 0, '2026-11-19 22:22:33.640051+00', '2026-11-19 22:22:33.640051+00');
INSERT INTO public.inventory VALUES ('bded66d5-de59-427e-828b-0f1e4cd2e6d9', 'watch-longines-master-collection', 10, 0, '2026-11-19 22:22:33.715951+00', '2026-11-19 22:22:33.715951+00');
INSERT INTO public.inventory VALUES ('0ae34873-6482-48b4-9fe6-2edac84ffc56', 'watch-longines-spirit', 10, 0, '2026-11-19 22:22:33.794594+00', '2026-11-19 22:22:33.794594+00');
INSERT INTO public.inventory VALUES ('2a15e1fe-6235-40b4-8d4a-047006e3762c', 'watch-tudor-black-bay', 10, 0, '2026-11-19 22:22:33.873518+00', '2026-11-19 22:22:33.873518+00');
INSERT INTO public.inventory VALUES ('5287a35f-3ae5-49c3-b8cf-b6898fef0ce3', 'watch-tudor-pelagos', 10, 0, '2026-11-19 22:22:33.956068+00', '2026-11-19 22:22:33.956068+00');
INSERT INTO public.inventory VALUES ('ffcf708f-c025-412c-94c5-807819e1effb', 'watch-grandseiko-snowflake', 10, 0, '2026-11-19 22:22:34.034475+00', '2026-11-19 22:22:34.034475+00');
INSERT INTO public.inventory VALUES ('beff5124-4c2b-4d7e-bcf1-d506f795d8f5', 'watch-grandseiko-spring-drive', 10, 0, '2026-11-19 22:22:34.114608+00', '2026-11-19 22:22:34.114608+00');
INSERT INTO public.inventory VALUES ('9c5ba52f-56a6-4c88-81d5-78d6cd7edda4', 'watch-oris-aquis', 10, 0, '2026-11-19 22:22:34.202365+00', '2026-11-19 22:22:34.202365+00');
INSERT INTO public.inventory VALUES ('f9810db2-9083-48ef-b0d9-73ba9ecb79a6', 'watch-oris-big-crown', 10, 0, '2026-11-19 22:22:34.303178+00', '2026-11-19 22:22:34.303178+00');
INSERT INTO public.inventory VALUES ('2d8736fa-b9dc-4015-b441-d2d410f06fea', 'watch-montblanc-1858', 10, 0, '2026-11-19 22:22:34.383996+00', '2026-11-19 22:22:34.383996+00');
INSERT INTO public.inventory VALUES ('a6abc292-6145-4cc3-8afa-ae66260a3be9', 'watch-montblanc-star-legacy', 10, 0, '2026-11-19 22:22:34.466203+00', '2026-11-19 22:22:34.466203+00');
INSERT INTO public.inventory VALUES ('9c45c114-2670-4dd0-9e15-910d5300d807', 'watch-chopard-mille-miglia', 10, 0, '2026-11-19 22:22:34.554488+00', '2026-11-19 22:22:34.554488+00');
INSERT INTO public.inventory VALUES ('60a7c338-4755-4cf5-99d9-0630ac1b199f', 'watch-chopard-luc', 10, 0, '2026-11-19 22:22:35.727326+00', '2026-11-19 22:22:35.727326+00');
INSERT INTO public.inventory VALUES ('7d49ebe8-c16b-42dd-a199-134ea1b818da', 'watch-piaget-polo', 10, 0, '2026-11-19 22:22:35.805686+00', '2026-11-19 22:22:35.805686+00');
INSERT INTO public.inventory VALUES ('bac86c73-248b-413b-a493-3cd34237ba53', 'watch-piaget-altiplano', 10, 0, '2026-11-19 22:22:35.882493+00', '2026-11-19 22:22:35.882493+00');
INSERT INTO public.inventory VALUES ('6431b4d0-dc37-438c-9dd8-095d1c455442', 'watch-gp-laureato', 10, 0, '2026-11-19 22:22:35.960084+00', '2026-11-19 22:22:35.960084+00');
INSERT INTO public.inventory VALUES ('d1a10acb-ddd7-4294-b107-00e75f176809', 'watch-gp-1966', 10, 0, '2026-11-19 22:22:36.039533+00', '2026-11-19 22:22:36.039533+00');
INSERT INTO public.inventory VALUES ('c577f08c-9a34-4630-a6fc-e235ff0a530f', 'watch-baumemercier-clifton', 10, 0, '2026-11-19 22:22:36.115927+00', '2026-11-19 22:22:36.115927+00');
INSERT INTO public.inventory VALUES ('df7fe333-b873-45f7-bf6f-77d98a0a44d2', 'watch-baumemercier-riviera', 10, 0, '2026-11-19 22:22:36.192248+00', '2026-11-19 22:22:36.192248+00');
INSERT INTO public.inventory VALUES ('831576fa-f032-4f0a-9e32-a89db4655721', 'watch-bellross-br03', 10, 0, '2026-11-19 22:22:36.269562+00', '2026-11-19 22:22:36.269562+00');
INSERT INTO public.inventory VALUES ('86638f15-6957-45ff-9316-7b01b2d41b81', 'watch-bellross-brv2', 10, 0, '2026-11-19 22:22:36.355374+00', '2026-11-19 22:22:36.355374+00');
INSERT INTO public.inventory VALUES ('a6aafbcb-6907-4d14-93da-5880df1900ca', 'watch-bulgari-octo-finissimo', 10, 0, '2026-11-19 22:22:36.436715+00', '2026-11-19 22:22:36.436715+00');
INSERT INTO public.inventory VALUES ('2c79977b-fc9f-454f-86da-ec93bfe50964', 'watch-bulgari-serpenti', 10, 0, '2026-11-19 22:22:36.517218+00', '2026-11-19 22:22:36.517218+00');
INSERT INTO public.inventory VALUES ('0af2a495-c864-48c1-a2f0-6be9da0ff08a', 'watch-franckmuller-vanguard', 10, 0, '2026-11-19 22:22:36.608645+00', '2026-11-19 22:22:36.608645+00');
INSERT INTO public.inventory VALUES ('0fe752b0-3299-4892-aae4-e413e40380d8', 'watch-franckmuller-casablanca', 10, 0, '2026-11-19 22:22:36.69159+00', '2026-11-19 22:22:36.69159+00');
INSERT INTO public.inventory VALUES ('d1e3b635-569f-47ec-af8f-3ccfbcfd5cfe', 'watch-ulyssenardin-marine', 10, 0, '2026-11-19 22:22:36.779267+00', '2026-11-19 22:22:36.779267+00');
INSERT INTO public.inventory VALUES ('e7491e31-aa18-488d-ab60-cc13ce2be0af', 'watch-ulyssenardin-diver', 10, 0, '2026-11-19 22:22:36.860662+00', '2026-11-19 22:22:36.860662+00');
INSERT INTO public.inventory VALUES ('942a01fc-62db-41cf-91e8-31bf2b2da60a', 'watch-blancpain-fifty-fathoms', 10, 0, '2026-11-19 22:22:37.093705+00', '2026-11-19 22:22:37.093705+00');
INSERT INTO public.inventory VALUES ('2eadee29-311b-4a6f-9588-afff9bb8cac2', 'watch-blancpain-villeret', 10, 0, '2026-11-19 22:22:37.169219+00', '2026-11-19 22:22:37.169219+00');
INSERT INTO public.inventory VALUES ('f88a7bf0-da59-42e5-ae2a-34ec4f876c1c', 'watch-glashutte-senator', 10, 0, '2026-11-19 22:22:37.244338+00', '2026-11-19 22:22:37.244338+00');
INSERT INTO public.inventory VALUES ('09797f7d-dea4-41db-a496-c8bfea819b07', 'watch-glashutte-panomatic', 10, 0, '2026-11-19 22:22:37.317045+00', '2026-11-19 22:22:37.317045+00');
INSERT INTO public.inventory VALUES ('ce4bdac0-2252-4e29-bb0e-e2437ab4b1f3', 'watch-moser-pioneer', 10, 0, '2026-11-19 22:22:37.387125+00', '2026-11-19 22:22:37.387125+00');
INSERT INTO public.inventory VALUES ('239ead9f-535f-4935-870c-d4484e51737a', 'watch-moser-endeavour', 10, 0, '2026-11-19 22:22:37.460982+00', '2026-11-19 22:22:37.460982+00');
INSERT INTO public.inventory VALUES ('3bb27691-c837-4ca3-b5a1-e5f8fb753417', 'watch-nomos-tangente', 10, 0, '2026-11-19 22:22:37.531781+00', '2026-11-19 22:22:37.531781+00');
INSERT INTO public.inventory VALUES ('b8d0259e-7ca9-4ffc-84da-571e225f4327', 'watch-nomos-club', 10, 0, '2026-11-19 22:22:37.60523+00', '2026-11-19 22:22:37.60523+00');
INSERT INTO public.inventory VALUES ('7baa0598-5830-4a3a-adff-c855d92da033', 'watch-rado-true', 10, 0, '2026-11-19 22:22:37.678301+00', '2026-11-19 22:22:37.678301+00');
INSERT INTO public.inventory VALUES ('56fe1e75-4e9f-460d-9437-a38519e146eb', 'watch-rado-captain-cook', 10, 0, '2026-11-19 22:22:37.750885+00', '2026-11-19 22:22:37.750885+00');
INSERT INTO public.inventory VALUES ('20b3054a-78e7-4f09-88e7-9f83fc43c64a', 'watch-sinn-556', 10, 0, '2026-11-19 22:22:37.828807+00', '2026-11-19 22:22:37.828807+00');
INSERT INTO public.inventory VALUES ('1f078672-f162-42e4-b75a-8afee7f13f06', 'watch-sinn-104', 10, 0, '2026-11-19 22:22:37.90996+00', '2026-11-19 22:22:37.90996+00');
INSERT INTO public.inventory VALUES ('7f47a4ac-9714-4892-b8b0-28db2a2e889b', 'watch-zodiac-super-sea-wolf', 10, 0, '2026-11-19 22:22:37.980461+00', '2026-11-19 22:22:37.980461+00');
INSERT INTO public.inventory VALUES ('b13f10a6-38d6-4b7a-bfd9-b258c04dac9e', 'watch-zodiac-olympos', 10, 0, '2026-11-19 22:22:38.050434+00', '2026-11-19 22:22:38.050434+00');
INSERT INTO public.inventory VALUES ('74baf12b-ebab-44e4-96ac-6309ff57fc04', 'watch-movado-museum', 10, 0, '2026-11-19 22:22:38.12557+00', '2026-11-19 22:22:38.12557+00');
INSERT INTO public.inventory VALUES ('c4334d77-9933-46fb-ad5e-88b1858224e7', 'watch-frederiqueconstant-classics', 10, 0, '2026-11-19 22:22:38.281492+00', '2026-11-19 22:22:38.281492+00');
INSERT INTO public.inventory VALUES ('d35d3017-586c-44c8-bc5f-a0e83a9ad207', 'watch-frederiqueconstant-highlife', 10, 0, '2026-11-19 22:22:38.351855+00', '2026-11-19 22:22:38.351855+00');
INSERT INTO public.inventory VALUES ('5c77dafe-d9a4-473a-951e-cc6a18796787', 'watch-alange-saxonia', 9, 1, '2026-11-19 22:22:36.934746+00', '2026-11-19 22:22:43.572044+00');
INSERT INTO public.inventory VALUES ('edbee6fb-fc00-4670-a5ba-a7f516a3c9da', 'watch-ap-code-1159', 9, 0, '2026-11-19 22:22:31.960618+00', '2026-11-19 22:22:51.81408+00');
INSERT INTO public.inventory VALUES ('9bf1dbe2-aff9-409d-bfd3-76bbc86dcd49', 'watch-alpina-startimer', 10, 0, '2026-11-19 22:22:38.50426+00', '2026-11-19 22:22:50.445+00');
INSERT INTO public.inventory VALUES ('74fd06f2-7791-48bf-9518-4843c0535981', 'watch-ap-royal-oak', 10, 0, '2026-11-19 22:22:30.884795+00', '2026-11-19 22:22:54.843482+00');
INSERT INTO public.inventory VALUES ('eb12b223-8842-4fc6-9689-b46eb0f8bee9', 'watch-movado-bold', 8, 2, '2026-11-19 22:22:38.202575+00', '2026-11-19 22:23:20.162884+00');
INSERT INTO public.inventory VALUES ('02aca150-aac2-4549-a790-121a2ab20269', 'watch-eberhard-scafograf', 10, 0, '2026-11-19 22:22:38.577098+00', '2026-11-19 22:22:38.577098+00');
INSERT INTO public.inventory VALUES ('f5d57452-5a73-4b37-b000-0d1ee6cd8c03', 'watch-eberhard-extrafort', 10, 0, '2026-11-19 22:22:38.658072+00', '2026-11-19 22:22:38.658072+00');
INSERT INTO public.inventory VALUES ('e4e46e1b-7312-44fb-b642-6cd7933b651b', 'watch-perrelet-turbine', 10, 0, '2026-11-19 22:22:38.743324+00', '2026-11-19 22:22:38.743324+00');
INSERT INTO public.inventory VALUES ('2209e185-6b7b-437c-943e-c2f371ff0b43', 'watch-perrelet-first-class', 10, 0, '2026-11-19 22:22:38.824302+00', '2026-11-19 22:22:38.824302+00');
INSERT INTO public.inventory VALUES ('168ea1e0-f853-400c-b55f-bc6e6fc807ec', 'watch-corum-admiral', 10, 0, '2026-11-19 22:22:38.907982+00', '2026-11-19 22:22:38.907982+00');
INSERT INTO public.inventory VALUES ('1bb9a90a-f4f6-4527-bd44-e193f0d30625', 'watch-corum-bubble', 10, 0, '2026-11-19 22:22:38.982065+00', '2026-11-19 22:22:38.982065+00');
INSERT INTO public.inventory VALUES ('3ebe17dc-734b-45ae-b92c-fbb1147ec35e', 'watch-chronoswiss-regulator', 10, 0, '2026-11-19 22:22:39.071288+00', '2026-11-19 22:22:39.071288+00');
INSERT INTO public.inventory VALUES ('2d6e372b-8588-4c3a-bfca-77b55588ac09', 'watch-chronoswiss-timemaster', 10, 0, '2026-11-19 22:22:39.157784+00', '2026-11-19 22:22:39.157784+00');
INSERT INTO public.inventory VALUES ('30a39207-6e6a-4092-9cd1-d4de75172577', 'watch-mauricelacroix-aikon', 10, 0, '2026-11-19 22:22:39.23731+00', '2026-11-19 22:22:39.23731+00');
INSERT INTO public.inventory VALUES ('6eea87f0-d3ae-4b21-a5d8-8b30a81118a9', 'watch-mauricelacroix-masterpiece', 10, 0, '2026-11-19 22:22:39.326976+00', '2026-11-19 22:22:39.326976+00');
INSERT INTO public.inventory VALUES ('1ec3da70-66f5-4d05-94c0-efb90fc28c08', 'watch-alange-1815', 9, 1, '2026-11-19 22:22:37.021593+00', '2026-11-19 22:22:42.086467+00');
INSERT INTO public.inventory VALUES ('b38edf2a-67e9-46a1-83d5-6295268ee635', 'watch-alpina-alpiner', 9, 0, '2026-11-19 22:22:38.431935+00', '2026-11-19 22:22:46.813079+00');
INSERT INTO public.inventory VALUES ('de116706-d901-4382-a5ef-834d813fcc13', 'watch-mido-commander', 4, 0, '2026-11-19 22:22:39.619594+00', '2026-11-19 22:24:28.450639+00');
INSERT INTO public.inventory VALUES ('888f17a4-ae0b-4883-ba71-0d39d20c85db', 'watch-mido-ocean-star', 0, 1, '2026-11-19 22:22:39.547728+00', '2026-11-19 22:23:18.038223+00');
INSERT INTO public.inventory VALUES ('5abd5d7f-e811-4d4b-b5ac-28b5ad55e682', 'watch-raymondweil-tango', 1, 0, '2026-11-19 22:22:39.475917+00', '2026-11-19 22:23:19.81+00');
INSERT INTO public.inventory VALUES ('4fdb1832-1c2c-4c4c-8629-d39f36b39cea', 'watch-raymondweil-freelancer', 9, 0, '2026-11-19 22:22:39.401088+00', '2026-11-19 22:24:12.458606+00');


--
-- Data for Name: inventory_reconciliation; Type: TABLE DATA; Schema: public; Owner: inventory
--



--
-- Data for Name: order_reservations; Type: TABLE DATA; Schema: public; Owner: inventory
--

INSERT INTO public.order_reservations VALUES ('aa615e69-9e4d-4af5-814e-8ae5c64d2b0c', 'f5c834c4-e586-4b99-a6d8-6a640462e35c', 0, 'watch-alange-1815', 1, 'active', '2026-11-19 22:22:42.086467+00', NULL);
INSERT INTO public.order_reservations VALUES ('c2193548-122a-4916-9035-eda88690e6fb', '1be7af50-9543-4b8a-bdc1-4806f8d37a8c', 0, 'watch-alange-saxonia', 1, 'active', '2026-11-19 22:22:43.572044+00', NULL);
INSERT INTO public.order_reservations VALUES ('49a5dc3d-3e7e-4a9d-8c78-a5394c03ee9a', 'bba759cf-dd8d-4528-985b-06f4f901318d', 0, 'watch-alpina-alpiner', 1, 'shipped', '2026-11-19 22:22:44.95256+00', NULL);
INSERT INTO public.order_reservations VALUES ('453a9014-8992-4acb-97a1-7601e4f88742', '44b7d7d1-8514-431c-b66e-79867bd41f3b', 0, 'watch-alpina-startimer', 1, 'released', '2026-11-19 22:22:48.578243+00', '2026-11-19 22:22:50.445+00');
INSERT INTO public.order_reservations VALUES ('eca304b9-84ae-49c2-a1a8-77dd21dd8f8d', '029a87c5-f14c-420f-b9bb-f39c75aeadd6', 0, 'watch-ap-code-1159', 1, 'shipped', '2026-11-19 22:22:50.011322+00', NULL);
INSERT INTO public.order_reservations VALUES ('9389444b-0196-49d4-ae92-20dd04ef7144', '94648338-5789-4b80-83f8-0967cc58bf6e', 0, 'watch-ap-royal-oak', 1, 'released', '2026-11-19 22:22:53.745164+00', '2026-11-19 22:22:54.843482+00');
INSERT INTO public.order_reservations VALUES ('2d9675bc-a8cf-4d0b-bbb5-a63ae776be5b', '382fe014-f6a7-4dd1-b766-68b0aba80fd2', 0, 'watch-mido-commander', 1, 'released', '2026-11-19 22:23:03.946905+00', '2026-11-19 22:23:05.382455+00');
INSERT INTO public.order_reservations VALUES ('a8343952-4a40-4680-af9d-18d197e7b458', '33e058a6-d8e9-4b97-9ade-ce7e8c9d072c', 0, 'watch-mido-commander', 1, 'released', '2026-11-19 22:23:06.181799+00', '2026-11-19 22:23:07.005173+00');
INSERT INTO public.order_reservations VALUES ('e017dce6-6d45-408a-a62c-4b832d02d7be', '8aced1d0-1f0b-4a60-845a-cfbeb6f17b35', 0, 'watch-mido-ocean-star', 1, 'released', '2026-11-19 22:23:08.15866+00', '2026-11-19 22:23:10.45419+00');
INSERT INTO public.order_reservations VALUES ('79921cc5-822d-4470-856c-e156eaacedf3', 'e7eb4653-0d79-49a0-9774-b9a6a27debc5', 0, 'watch-mido-ocean-star', 1, 'released', '2026-11-19 22:23:11.297898+00', '2026-11-19 22:23:12.916725+00');
INSERT INTO public.order_reservations VALUES ('60eb1947-2860-49a2-bef4-1d7ef9b347be', 'cc9bd283-21e1-40d7-930d-0db6fa75ad92', 0, 'watch-mido-commander', 1, 'released', '2026-11-19 22:23:13.158925+00', '2026-11-19 22:23:15.017945+00');
INSERT INTO public.order_reservations VALUES ('8cc837b8-9a33-4ea8-b1be-14b100480280', '2b58cd87-b751-475b-8c3f-3db3228cd019', 0, 'watch-mido-ocean-star', 1, 'released', '2026-11-19 22:23:14.468754+00', '2026-11-19 22:23:15.923936+00');
INSERT INTO public.order_reservations VALUES ('3398c9f3-be0c-4434-95c8-7bdaa83b0f62', 'bfbde531-a5a9-4c93-8297-92fe830b733e', 0, 'watch-mido-ocean-star', 1, 'released', '2026-11-19 22:23:16.69883+00', '2026-11-19 22:23:16.738221+00');
INSERT INTO public.order_reservations VALUES ('9dd077fa-4e00-4e2b-965c-610d62f236e2', 'c76cad6d-6843-42f2-b2fb-9bd4b9619071', 0, 'watch-mido-ocean-star', 1, 'active', '2026-11-19 22:23:16.92882+00', NULL);
INSERT INTO public.order_reservations VALUES ('5831041e-ce6c-4699-8750-e5eb0193ed2c', 'f2d2077d-9898-4c22-b8ab-6336049b17d9', 0, 'watch-mido-commander', 1, 'released', '2026-11-19 22:23:16.215652+00', '2026-11-19 22:23:18.524801+00');
INSERT INTO public.order_reservations VALUES ('4276d9c9-997a-4c03-bdac-ce81acb874c3', '32cf7828-01d6-4094-bc74-6b5f3a6e4b9f', 0, 'watch-movado-bold', 1, 'active', '2026-11-19 22:23:18.947059+00', NULL);
INSERT INTO public.order_reservations VALUES ('1aa1486e-6543-48b6-ad4b-4c6d32b6f595', '5b667744-ba4b-4dba-9069-0544e4bea86a', 0, 'watch-movado-bold', 1, 'active', '2026-11-19 22:23:20.162884+00', NULL);
INSERT INTO public.order_reservations VALUES ('f763c236-ec13-41be-bd6e-c07af63717dc', '6b76a60c-623d-45bf-a03c-fffe2a6ce1a7', 0, 'watch-mido-commander', 1, 'released', '2026-11-19 22:23:20.135889+00', '2026-11-19 22:23:22.535423+00');
INSERT INTO public.order_reservations VALUES ('592ab5f3-7c3c-4ecc-914c-5e779c09baaf', '28261126-e807-44b7-a917-9d2ad3829b0c', 0, 'watch-mido-commander', 1, 'shipped', '2026-11-19 22:23:25.961484+00', NULL);
INSERT INTO public.order_reservations VALUES ('4d22bb19-c3a6-4124-ac3f-18c13665fd3f', 'c57aec22-b428-43c6-a969-4926a7d68cd7', 0, 'watch-mido-commander', 1, 'released', '2026-11-19 22:23:35.955112+00', '2026-11-19 22:23:37.07896+00');
INSERT INTO public.order_reservations VALUES ('dda11347-c563-4914-b638-b14163f66073', '80037162-00ae-44a5-bba4-1cdacca80fa0', 0, 'watch-raymondweil-freelancer', 1, 'released', '2026-11-19 22:23:36.304212+00', '2026-11-19 22:23:38.521417+00');
INSERT INTO public.order_reservations VALUES ('9e64d046-4c21-40d9-9e41-62617c99bfd7', '889b13e8-2710-48f8-954c-90cfa0b602eb', 0, 'watch-mido-commander', 1, 'released', '2026-11-19 22:23:38.631967+00', '2026-11-19 22:23:40.545181+00');
INSERT INTO public.order_reservations VALUES ('90dfc8f1-fa66-4e1c-b42a-384f6c759aef', '259bd072-e37a-4342-b7b3-6d467c5a3e16', 0, 'watch-raymondweil-freelancer', 1, 'released', '2026-11-19 22:23:40.4938+00', '2026-11-19 22:23:42.032747+00');
INSERT INTO public.order_reservations VALUES ('ec9c2461-49ee-4710-9cad-94d37c8fb752', 'd70cf44e-b32d-40fb-85c9-35a9e776fa9e', 0, 'watch-mido-commander', 1, 'shipped', '2026-11-19 22:23:41.62207+00', NULL);
INSERT INTO public.order_reservations VALUES ('df6fe9f8-83ec-4e86-925e-303d7c77a22c', '58e9b075-02ee-4fc6-8a2e-e810384d5907', 0, 'watch-raymondweil-freelancer', 1, 'released', '2026-11-19 22:23:43.77954+00', '2026-11-19 22:23:45.538792+00');
INSERT INTO public.order_reservations VALUES ('f375744c-00ff-4b2a-b7d0-8daefecc3ba0', '2fc03e9c-22c4-40e1-bd7a-75862fc8127b', 0, 'watch-mido-commander', 1, 'shipped', '2026-11-19 22:23:45.571025+00', NULL);
INSERT INTO public.order_reservations VALUES ('61006122-c3ea-419a-a366-3326c59ec815', '1c8eb10b-8f7d-45e9-9752-104aeeea299e', 0, 'watch-raymondweil-freelancer', 1, 'released', '2026-11-19 22:23:46.799099+00', '2026-11-19 22:23:49.544302+00');
INSERT INTO public.order_reservations VALUES ('1b1cbd79-990d-4383-9cf2-40e65f7c113c', 'e61fff0d-0142-47f3-85ac-b8e90c0d6e4f', 0, 'watch-raymondweil-freelancer', 1, 'released', '2026-11-19 22:23:50.868174+00', '2026-11-19 22:23:52.568025+00');
INSERT INTO public.order_reservations VALUES ('2952e53e-ebbd-48dc-ba55-2617b199ea6d', '9763781d-e270-4aa2-a4f8-f41ffae26734', 0, 'watch-mido-commander', 1, 'shipped', '2026-11-19 22:23:50.868167+00', NULL);
INSERT INTO public.order_reservations VALUES ('6e46d990-0190-4499-9a09-e81f00b8d748', '4e5e6f4d-55ad-492f-b261-3fad3e3ef20e', 0, 'watch-raymondweil-freelancer', 1, 'released', '2026-11-19 22:23:53.674132+00', '2026-11-19 22:23:56.541316+00');
INSERT INTO public.order_reservations VALUES ('781b93eb-3f6d-408f-b53a-09a872ffd334', '1bcd43b6-ac9a-4bad-a595-2b75ea7e0abf', 0, 'watch-mido-commander', 1, 'shipped', '2026-11-19 22:23:59.709341+00', NULL);
INSERT INTO public.order_reservations VALUES ('db6e5b44-2322-469f-9df6-2296b9e40569', '2f975326-9d4a-42bc-8de1-ed8c3d793854', 0, 'watch-raymondweil-freelancer', 1, 'released', '2026-11-19 22:24:00.400257+00', '2026-11-19 22:24:03.861303+00');
INSERT INTO public.order_reservations VALUES ('57492b46-0b2c-43b3-958c-6f5320621f39', '65590c5b-5f45-4464-87b1-239cd0ecf71f', 0, 'watch-mido-commander', 1, 'shipped', '2026-11-19 22:24:07.503713+00', NULL);
INSERT INTO public.order_reservations VALUES ('b6354cf2-4922-4432-b5b2-5c9e0e6908b8', '02342b3f-e565-4637-8db9-4f321b0955f3', 0, 'watch-raymondweil-freelancer', 1, 'shipped', '2026-11-19 22:24:06.858861+00', NULL);
INSERT INTO public.order_reservations VALUES ('8ad44200-8033-4c75-9c3d-931859a13f47', '8f767f21-d355-4e6f-8aac-6c885110da71', 0, 'watch-mido-commander', 1, 'released', '2026-11-19 22:24:12.440574+00', '2026-11-19 22:24:13.914644+00');
INSERT INTO public.order_reservations VALUES ('63a983e7-7c36-47b6-836e-ceaa0ddc0ceb', '0d0be7a6-a5a0-4173-8464-acb4b8f9554f', 0, 'watch-mido-commander', 1, 'released', '2026-11-19 22:24:15.112697+00', '2026-11-19 22:24:17.416413+00');
INSERT INTO public.order_reservations VALUES ('03bb0a91-56e2-4df2-962a-c93a8d31747a', '9032a13d-0f56-425c-873a-3355fdf7e6ec', 0, 'watch-mido-commander', 1, 'released', '2026-11-19 22:24:18.95373+00', '2026-11-19 22:24:21.427571+00');
INSERT INTO public.order_reservations VALUES ('9eaec5c8-f904-40f1-9314-5494c9d8f2e9', 'feab7481-f512-43a9-8db0-f75bd0c84979', 0, 'watch-mido-commander', 1, 'released', '2026-11-19 22:24:22.830966+00', '2026-11-19 22:24:25.447068+00');
INSERT INTO public.order_reservations VALUES ('442a94d1-b1f3-4e50-b006-3ddf45378d51', '7396cc2e-e9c0-418b-8c98-aa8da862ff1d', 0, 'watch-mido-commander', 1, 'released', '2026-11-19 22:24:27.39706+00', '2026-11-19 22:24:28.450639+00');


--
-- PostgreSQL database dump complete
--

\unrestrict 9dimPYu5KTKdlub0gf9WfNicFaUawFHMUqSu7IdSiEtazdYcegTlIHmLxWMxQDt

