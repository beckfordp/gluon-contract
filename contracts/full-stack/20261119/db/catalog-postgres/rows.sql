--
-- PostgreSQL database dump
--

\restrict Cz68VjUFAtpiBXApHYMm5y78IVSg0T6s5mafm1Gr7gANe1WZ5udexZRFAVTmO8d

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
-- Data for Name: catalog; Type: TABLE DATA; Schema: public; Owner: catalog
--

INSERT INTO public.catalog VALUES ('cea4fe35-a674-43e5-91c4-88aafffa463f', 'Rolex Submariner', 'Iconic diver''s watch, 41mm stainless steel case', 950000, 'watch-rolex-submariner', '2026-11-19 22:22:19.772387+00', '2026-11-19 22:22:19.772387+00');
INSERT INTO public.catalog VALUES ('6f346de0-b539-423b-b9ac-9c6da9638d4c', 'Omega Speedmaster Moonwatch', 'Legendary chronograph worn on the moon', 720000, 'watch-omega-speedmaster', '2026-11-19 22:22:19.852529+00', '2026-11-19 22:22:19.852529+00');
INSERT INTO public.catalog VALUES ('948cd798-507a-4e30-a56b-25070da9ae86', 'Patek Philippe Nautilus', 'Luxury sports watch with a blue dial', 3500000, 'watch-patek-nautilus', '2026-11-19 22:22:19.926037+00', '2026-11-19 22:22:19.926037+00');
INSERT INTO public.catalog VALUES ('c89d57f9-230c-48fb-859f-ffd2834a83fe', 'Audemars Piguet Royal Oak', 'Octagonal bezel, tapisserie dial', 2850000, 'watch-ap-royal-oak', '2026-11-19 22:22:19.999869+00', '2026-11-19 22:22:19.999869+00');
INSERT INTO public.catalog VALUES ('fcca0f51-6581-45e7-b756-37794f8b86dd', 'Tag Heuer Carrera', 'Classic motorsport-inspired chronograph', 430000, 'watch-tagheuer-carrera', '2026-11-19 22:22:20.079209+00', '2026-11-19 22:22:20.079209+00');
INSERT INTO public.catalog VALUES ('50b6d678-2220-4c6b-b9da-117e6404643d', 'Breitling Navitimer', 'Pilot''s watch with slide-rule bezel', 890000, 'watch-breitling-navitimer', '2026-11-19 22:22:20.169803+00', '2026-11-19 22:22:20.169803+00');
INSERT INTO public.catalog VALUES ('1a5cd5db-5a6e-4f32-afc9-5e7183e2baf6', 'IWC Portugieser', 'Clean dial, large case, in-house movement', 1240000, 'watch-iwc-portugieser', '2026-11-19 22:22:20.264333+00', '2026-11-19 22:22:20.264333+00');
INSERT INTO public.catalog VALUES ('84f5b2d9-9a5c-47a1-9f53-630292a8fd23', 'Cartier Santos', 'Square-cased watch with exposed screws', 785000, 'watch-cartier-santos', '2026-11-19 22:22:20.346533+00', '2026-11-19 22:22:20.346533+00');
INSERT INTO public.catalog VALUES ('aafb580b-799f-4117-b806-505d4bafd6b1', 'Jaeger-LeCoultre Reverso', 'Reversible rectangular case, Art Deco heritage', 1120000, 'watch-jlc-reverso', '2026-11-19 22:22:20.422269+00', '2026-11-19 22:22:20.422269+00');
INSERT INTO public.catalog VALUES ('a0f3be33-aae7-4f45-9036-447dd595d965', 'Vacheron Constantin Overseas', 'Integrated-bracelet sports watch', 2400000, 'watch-vc-overseas', '2026-11-19 22:22:20.500096+00', '2026-11-19 22:22:20.500096+00');
INSERT INTO public.catalog VALUES ('2137fe6b-4789-450d-b914-a4389a402b04', 'Rolex Daytona', 'Legendary racing chronograph, Oystersteel case', 2200000, 'watch-rolex-daytona', '2026-11-19 22:22:20.574105+00', '2026-11-19 22:22:20.574105+00');
INSERT INTO public.catalog VALUES ('4a35ee30-43bf-405a-8de6-cdd9a014dc69', 'Rolex GMT-Master II', 'Dual-time travel watch, Jubilee bracelet', 1850000, 'watch-rolex-gmt-master-ii', '2026-11-19 22:22:20.652228+00', '2026-11-19 22:22:20.652228+00');
INSERT INTO public.catalog VALUES ('22f127f7-b935-4481-b1bc-41013be6325a', 'Omega Seamaster Diver 300M', 'Master Chronometer dive watch, wave-pattern dial', 890000, 'watch-omega-seamaster-diver-300m', '2026-11-19 22:22:20.733851+00', '2026-11-19 22:22:20.733851+00');
INSERT INTO public.catalog VALUES ('f3ffe2cf-f1bd-4f43-86c5-8311741fee3b', 'Omega Constellation', 'Observatory-inspired dress watch with claws', 680000, 'watch-omega-constellation', '2026-11-19 22:22:20.808198+00', '2026-11-19 22:22:20.808198+00');
INSERT INTO public.catalog VALUES ('be01ef0f-b2be-4cbb-8370-2c3cd31b28f0', 'Patek Philippe Calatrava', 'Understated round dress watch, hobnail bezel', 3200000, 'watch-patek-calatrava', '2026-11-19 22:22:20.895121+00', '2026-11-19 22:22:20.895121+00');
INSERT INTO public.catalog VALUES ('662dff32-da2f-445c-97e1-cb1c3e5b5862', 'Patek Philippe Aquanaut', 'Tropical-strap sports watch, embossed dial', 3400000, 'watch-patek-aquanaut', '2026-11-19 22:22:20.979755+00', '2026-11-19 22:22:20.979755+00');
INSERT INTO public.catalog VALUES ('55dfa8dd-8764-4874-876e-9144c891050d', 'Audemars Piguet Code 11.59', 'Curved sapphire case, contemporary dress watch', 3100000, 'watch-ap-code-1159', '2026-11-19 22:22:21.136724+00', '2026-11-19 22:22:21.136724+00');
INSERT INTO public.catalog VALUES ('13c45aeb-4586-4018-b763-68502ad1e9fb', 'Audemars Piguet Royal Oak Offshore', 'Oversized sports chronograph', 3350000, 'watch-ap-royal-oak-offshore', '2026-11-19 22:22:21.389423+00', '2026-11-19 22:22:21.389423+00');
INSERT INTO public.catalog VALUES ('f0e128eb-91a2-406d-a375-0ec5d92634e4', 'Tag Heuer Monaco', 'Square-cased racing chronograph', 550000, 'watch-tagheuer-monaco', '2026-11-19 22:22:21.477123+00', '2026-11-19 22:22:21.477123+00');
INSERT INTO public.catalog VALUES ('dec385e9-f0a7-4c91-a4c0-456b71f08011', 'Tag Heuer Aquaracer', 'Professional dive watch, ceramic bezel', 480000, 'watch-tagheuer-aquaracer', '2026-11-19 22:22:21.555863+00', '2026-11-19 22:22:21.555863+00');
INSERT INTO public.catalog VALUES ('927f25d5-be47-4086-8e67-11001fd17323', 'Breitling Superocean', 'Rotating dive bezel, Super-LumiNova markers', 520000, 'watch-breitling-superocean', '2026-11-19 22:22:21.6383+00', '2026-11-19 22:22:21.6383+00');
INSERT INTO public.catalog VALUES ('99798b88-a018-4f37-a471-316be84600ed', 'Breitling Chronomat', 'Rouleaux-bracelet pilot''s chronograph', 780000, 'watch-breitling-chronomat', '2026-11-19 22:22:21.726305+00', '2026-11-19 22:22:21.726305+00');
INSERT INTO public.catalog VALUES ('ddf71aae-414f-46c0-87af-128d70b991e9', 'IWC Pilot''s Watch Mark XX', 'Clean aviation dial, soft-iron inner case', 620000, 'watch-iwc-pilots-mark-xx', '2026-11-19 22:22:21.809613+00', '2026-11-19 22:22:21.809613+00');
INSERT INTO public.catalog VALUES ('ea840ca2-a614-4ec1-87ce-af19230a479c', 'IWC Ingenieur', 'Integrated-bracelet engineering icon', 980000, 'watch-iwc-ingenieur', '2026-11-19 22:22:21.893979+00', '2026-11-19 22:22:21.893979+00');
INSERT INTO public.catalog VALUES ('7eee2fe7-76ae-42ee-bda1-c7ca16afb39e', 'Cartier Tank', 'Rectangular case, Roman numeral dial', 680000, 'watch-cartier-tank', '2026-11-19 22:22:21.980444+00', '2026-11-19 22:22:21.980444+00');
INSERT INTO public.catalog VALUES ('22b0fa85-50dc-4113-be4c-a4f127f0fca8', 'Cartier Ballon Bleu', 'Curved case with guarded crown', 750000, 'watch-cartier-ballon-bleu', '2026-11-19 22:22:22.059204+00', '2026-11-19 22:22:22.059204+00');
INSERT INTO public.catalog VALUES ('d25ce164-66dd-4aa4-a686-d5ef3264775b', 'Jaeger-LeCoultre Master Control', 'Three-hand dress watch, in-house caliber', 920000, 'watch-jlc-master-control', '2026-11-19 22:22:22.143593+00', '2026-11-19 22:22:22.143593+00');
INSERT INTO public.catalog VALUES ('ebd31865-d94f-467e-93b8-07e5c784a9dd', 'Jaeger-LeCoultre Polaris', 'Vintage-inspired dive watch', 1050000, 'watch-jlc-polaris', '2026-11-19 22:22:22.269697+00', '2026-11-19 22:22:22.269697+00');
INSERT INTO public.catalog VALUES ('83478b1c-a901-4f10-9675-ddeb6ccc5c4f', 'Vacheron Constantin Patrimony', 'Minimalist dress watch, Geneva hallmark', 2600000, 'watch-vc-patrimony', '2026-11-19 22:22:22.349549+00', '2026-11-19 22:22:22.349549+00');
INSERT INTO public.catalog VALUES ('7f1c4519-2d83-4ce7-b216-8a637fa4cb79', 'Vacheron Constantin Fiftysix', 'Octagonal bezel, self-winding movement', 1950000, 'watch-vc-fiftysix', '2026-11-19 22:22:22.420497+00', '2026-11-19 22:22:22.420497+00');
INSERT INTO public.catalog VALUES ('472a0591-eacb-4716-9f7b-36db92101e24', 'Panerai Luminor', 'Cushion case, patented crown-protecting bridge', 850000, 'watch-panerai-luminor', '2026-11-19 22:22:22.494049+00', '2026-11-19 22:22:22.494049+00');
INSERT INTO public.catalog VALUES ('ee50ee3f-38f8-4cf7-bc95-a4a013f33ace', 'Panerai Radiomir', 'Wire-lug case, vintage cushion silhouette', 790000, 'watch-panerai-radiomir', '2026-11-19 22:22:22.570255+00', '2026-11-19 22:22:22.570255+00');
INSERT INTO public.catalog VALUES ('96a202be-1646-4fdd-9908-ece0dbfda06c', 'Hublot Big Bang', 'Fusion of materials, exposed chronograph movement', 1450000, 'watch-hublot-big-bang', '2026-11-19 22:22:22.652446+00', '2026-11-19 22:22:22.652446+00');
INSERT INTO public.catalog VALUES ('a338b73a-1ad1-4760-92d4-41c7524ff95d', 'Hublot Classic Fusion', 'Slim case, interchangeable strap system', 960000, 'watch-hublot-classic-fusion', '2026-11-19 22:22:22.731179+00', '2026-11-19 22:22:22.731179+00');
INSERT INTO public.catalog VALUES ('52d2db8f-40a6-4822-97df-860a11afc403', 'Zenith Chronomaster', 'High-frequency El Primero chronograph', 920000, 'watch-zenith-chronomaster', '2026-11-19 22:22:22.806337+00', '2026-11-19 22:22:22.806337+00');
INSERT INTO public.catalog VALUES ('01fe532e-ff5e-4690-ae5d-46497d3773d2', 'Zenith Defy', 'Skeletonized futuristic sports watch', 870000, 'watch-zenith-defy', '2026-11-19 22:22:22.882913+00', '2026-11-19 22:22:22.882913+00');
INSERT INTO public.catalog VALUES ('f819afdd-3dbd-43d2-b0ca-a91fbb99e29d', 'Breguet Classique', 'Guilloche dial, coin-edge case', 2850000, 'watch-breguet-classique', '2026-11-19 22:22:22.966384+00', '2026-11-19 22:22:22.966384+00');
INSERT INTO public.catalog VALUES ('3657cab0-7ac4-40a3-a603-816a30af6821', 'Breguet Marine', 'Fluted bezel, nautical heritage', 1750000, 'watch-breguet-marine', '2026-11-19 22:22:23.051606+00', '2026-11-19 22:22:23.051606+00');
INSERT INTO public.catalog VALUES ('bbbd96b2-d024-46d9-ba36-87fba4a27b1e', 'Longines Master Collection', 'Moonphase dress watch, railway dial', 480000, 'watch-longines-master-collection', '2026-11-19 22:22:23.133465+00', '2026-11-19 22:22:23.133465+00');
INSERT INTO public.catalog VALUES ('2b6249b0-96ba-45d7-a59b-671a8db7e63e', 'Longines Spirit', 'Pilot-inspired chronometer, brushed steel case', 520000, 'watch-longines-spirit', '2026-11-19 22:22:23.213037+00', '2026-11-19 22:22:23.213037+00');
INSERT INTO public.catalog VALUES ('8c58d53e-00ce-4cf0-bac8-7812f6938b20', 'Tudor Black Bay', 'Snowflake hands, heritage dive watch', 430000, 'watch-tudor-black-bay', '2026-11-19 22:22:23.287693+00', '2026-11-19 22:22:23.287693+00');
INSERT INTO public.catalog VALUES ('a9c8a65e-23ac-4ca3-a221-ae964d2c8224', 'Tudor Pelagos', 'Titanium dive watch, helium escape valve', 470000, 'watch-tudor-pelagos', '2026-11-19 22:22:23.371026+00', '2026-11-19 22:22:23.371026+00');
INSERT INTO public.catalog VALUES ('8c95604f-1e14-43da-bb39-a087613ccf59', 'Grand Seiko Snowflake', 'Textured dial inspired by fresh snow', 580000, 'watch-grandseiko-snowflake', '2026-11-19 22:22:23.488634+00', '2026-11-19 22:22:23.488634+00');
INSERT INTO public.catalog VALUES ('f6d02ef9-5efb-40b1-af2f-60bd25428ebf', 'Grand Seiko Spring Drive', 'Glide-motion seconds hand, zaratsu polishing', 720000, 'watch-grandseiko-spring-drive', '2026-11-19 22:22:23.60966+00', '2026-11-19 22:22:23.60966+00');
INSERT INTO public.catalog VALUES ('34b0d7e0-49a4-4720-8245-18275a33ffd3', 'Oris Aquis', 'Rotating bezel, 300m dive rating', 450000, 'watch-oris-aquis', '2026-11-19 22:22:24.880221+00', '2026-11-19 22:22:24.880221+00');
INSERT INTO public.catalog VALUES ('e92ade40-5ea5-4719-8a50-c95dd344ed90', 'Oris Big Crown', 'Pilot''s watch heritage, oversized crown', 440000, 'watch-oris-big-crown', '2026-11-19 22:22:24.965465+00', '2026-11-19 22:22:24.965465+00');
INSERT INTO public.catalog VALUES ('37bbad55-bc57-4872-947e-ded5899e6bb0', 'Montblanc 1858', 'Vintage military styling, bronze case option', 510000, 'watch-montblanc-1858', '2026-11-19 22:22:25.062638+00', '2026-11-19 22:22:25.062638+00');
INSERT INTO public.catalog VALUES ('a7e6f3da-e0db-4d72-b3c4-177292f3b052', 'Montblanc Star Legacy', 'Classic round case, railway-track minute ring', 530000, 'watch-montblanc-star-legacy', '2026-11-19 22:22:25.156165+00', '2026-11-19 22:22:25.156165+00');
INSERT INTO public.catalog VALUES ('badb9df5-6440-47ad-9fa3-b28660426d2b', 'Chopard Mille Miglia', 'Racing chronograph, tachymeter bezel', 680000, 'watch-chopard-mille-miglia', '2026-11-19 22:22:25.266008+00', '2026-11-19 22:22:25.266008+00');
INSERT INTO public.catalog VALUES ('33fb8136-223e-401a-b8af-86531bef143e', 'Chopard L.U.C', 'In-house movement, Geneva Seal dress watch', 1450000, 'watch-chopard-luc', '2026-11-19 22:22:25.344141+00', '2026-11-19 22:22:25.344141+00');
INSERT INTO public.catalog VALUES ('503af9cb-d0da-4a28-be3f-f274bf91b4f5', 'Piaget Polo', 'Integrated bracelet, slim sports case', 1250000, 'watch-piaget-polo', '2026-11-19 22:22:25.414925+00', '2026-11-19 22:22:25.414925+00');
INSERT INTO public.catalog VALUES ('dbfb4146-9131-4335-8c20-c46b7a175a45', 'Piaget Altiplano', 'Ultra-thin dress watch', 1150000, 'watch-piaget-altiplano', '2026-11-19 22:22:25.489676+00', '2026-11-19 22:22:25.489676+00');
INSERT INTO public.catalog VALUES ('4bb4e2d9-cc97-4ea2-aafb-2c81e3a81b6e', 'Girard-Perregaux Laureato', 'Octagonal bezel, integrated bracelet', 980000, 'watch-gp-laureato', '2026-11-19 22:22:25.576082+00', '2026-11-19 22:22:25.576082+00');
INSERT INTO public.catalog VALUES ('fc87d31b-ec99-41db-8cf4-1b8432a2362f', 'Girard-Perregaux 1966', 'Classic round case, slim profile', 720000, 'watch-gp-1966', '2026-11-19 22:22:25.658537+00', '2026-11-19 22:22:25.658537+00');
INSERT INTO public.catalog VALUES ('3d106c76-37a6-44e0-88bb-367c99802304', 'Baume & Mercier Clifton', 'Vintage-inspired dress watch', 460000, 'watch-baumemercier-clifton', '2026-11-19 22:22:25.740177+00', '2026-11-19 22:22:25.740177+00');
INSERT INTO public.catalog VALUES ('3c1deacf-e57f-4c58-b1f3-e5507c181682', 'Baume & Mercier Riviera', 'Cushion case sports watch', 500000, 'watch-baumemercier-riviera', '2026-11-19 22:22:25.820512+00', '2026-11-19 22:22:25.820512+00');
INSERT INTO public.catalog VALUES ('1394aa37-87ae-4509-a9ba-11c7e8960448', 'Bell & Ross BR 03', 'Square aviation-instrument case', 480000, 'watch-bellross-br03', '2026-11-19 22:22:25.903598+00', '2026-11-19 22:22:25.903598+00');
INSERT INTO public.catalog VALUES ('a6bd0f81-7789-4d40-bb94-ff68e8409c62', 'Bell & Ross BR V2', 'Round pilot''s chronograph', 560000, 'watch-bellross-brv2', '2026-11-19 22:22:25.985982+00', '2026-11-19 22:22:25.985982+00');
INSERT INTO public.catalog VALUES ('407139df-a9f7-493f-9e94-cd2bf796336f', 'Bulgari Octo Finissimo', 'Faceted ultra-thin case', 1650000, 'watch-bulgari-octo-finissimo', '2026-11-19 22:22:26.091231+00', '2026-11-19 22:22:26.091231+00');
INSERT INTO public.catalog VALUES ('9c783395-196a-4d81-8620-54953e89c2f2', 'Bulgari Serpenti', 'Coiled bracelet-case dress watch', 1350000, 'watch-bulgari-serpenti', '2026-11-19 22:22:26.243613+00', '2026-11-19 22:22:26.243613+00');
INSERT INTO public.catalog VALUES ('8ecbbb8d-024e-4737-9385-a410ca4a61a3', 'Franck Muller Vanguard', 'Curved tonneau case, bold numerals', 1250000, 'watch-franckmuller-vanguard', '2026-11-19 22:22:26.318654+00', '2026-11-19 22:22:26.318654+00');
INSERT INTO public.catalog VALUES ('8e489c7a-a085-44b4-80c1-806736f0d7a1', 'Franck Muller Casablanca', 'Art Deco tonneau dress watch', 1150000, 'watch-franckmuller-casablanca', '2026-11-19 22:22:26.395727+00', '2026-11-19 22:22:26.395727+00');
INSERT INTO public.catalog VALUES ('7e363690-802e-4162-9994-7bb1ff626b94', 'Ulysse Nardin Marine', 'Nautical chronometer heritage', 980000, 'watch-ulyssenardin-marine', '2026-11-19 22:22:26.473954+00', '2026-11-19 22:22:26.473954+00');
INSERT INTO public.catalog VALUES ('f7738850-868a-4c3b-b7d1-58acfe984b94', 'Ulysse Nardin Diver', 'Rotating bezel, lume-filled dial', 720000, 'watch-ulyssenardin-diver', '2026-11-19 22:22:26.55176+00', '2026-11-19 22:22:26.55176+00');
INSERT INTO public.catalog VALUES ('d0777b75-1834-488e-bd71-d614b2a618b8', 'A. Lange & Sohne Saxonia', 'Outsized date, German dress watch', 2650000, 'watch-alange-saxonia', '2026-11-19 22:22:26.638178+00', '2026-11-19 22:22:26.638178+00');
INSERT INTO public.catalog VALUES ('e52ddb0d-8992-46b7-b2cd-cbdc9dfc6d51', 'A. Lange & Sohne 1815', 'Classic railway-track dial', 2450000, 'watch-alange-1815', '2026-11-19 22:22:26.718452+00', '2026-11-19 22:22:26.718452+00');
INSERT INTO public.catalog VALUES ('a8cee9be-7a14-4db2-9061-6c9626df472e', 'Blancpain Fifty Fathoms', 'Pioneering modern dive watch', 1850000, 'watch-blancpain-fifty-fathoms', '2026-11-19 22:22:26.80302+00', '2026-11-19 22:22:26.80302+00');
INSERT INTO public.catalog VALUES ('016ab38b-f47f-44cc-a101-4435f6b727c8', 'Blancpain Villeret', 'Ultra-slim complication dress watch', 2150000, 'watch-blancpain-villeret', '2026-11-19 22:22:26.887517+00', '2026-11-19 22:22:26.887517+00');
INSERT INTO public.catalog VALUES ('6a76d83b-6345-4a36-b399-8cd908da54d4', 'Glashutte Original Senator', 'German precision dress watch', 1450000, 'watch-glashutte-senator', '2026-11-19 22:22:26.957153+00', '2026-11-19 22:22:26.957153+00');
INSERT INTO public.catalog VALUES ('cdb69d03-b6ca-478e-8f56-bb79c50ca495', 'Glashutte Original PanoMatic', 'Off-center panorama date display', 1650000, 'watch-glashutte-panomatic', '2026-11-19 22:22:27.043084+00', '2026-11-19 22:22:27.043084+00');
INSERT INTO public.catalog VALUES ('4c197dc5-93b8-43b3-a29f-be01935f4b17', 'H. Moser & Cie Pioneer', 'Fume dial, minimalist dress watch', 1250000, 'watch-moser-pioneer', '2026-11-19 22:22:27.122224+00', '2026-11-19 22:22:27.122224+00');
INSERT INTO public.catalog VALUES ('51d5ad42-920c-4976-9e3e-508dafd94a71', 'H. Moser & Cie Endeavour', 'Hand-wound, no-logo dial philosophy', 1150000, 'watch-moser-endeavour', '2026-11-19 22:22:27.199255+00', '2026-11-19 22:22:27.199255+00');
INSERT INTO public.catalog VALUES ('c11e106f-c389-4f7b-b86f-0d58d131c409', 'Nomos Glashutte Tangente', 'Bauhaus-inspired minimalist dial', 480000, 'watch-nomos-tangente', '2026-11-19 22:22:27.273864+00', '2026-11-19 22:22:27.273864+00');
INSERT INTO public.catalog VALUES ('6c570cc0-312f-4cf1-91cc-7653e3d862ef', 'Nomos Glashutte Club', 'Sporty round case, clean dial', 450000, 'watch-nomos-club', '2026-11-19 22:22:27.353187+00', '2026-11-19 22:22:27.353187+00');
INSERT INTO public.catalog VALUES ('697604d2-c3fd-4b4e-90d0-5acadc6ec78e', 'Rado True', 'High-tech ceramic case construction', 430000, 'watch-rado-true', '2026-11-19 22:22:27.425601+00', '2026-11-19 22:22:27.425601+00');
INSERT INTO public.catalog VALUES ('34d81c51-2d6d-4fbb-ae9e-1fbdd9bdac0f', 'Rado Captain Cook', 'Vintage dive watch reissue', 460000, 'watch-rado-captain-cook', '2026-11-19 22:22:27.501503+00', '2026-11-19 22:22:27.501503+00');
INSERT INTO public.catalog VALUES ('ca4b3f9e-fb18-48ec-b72a-76c6ef804305', 'Sinn 556', 'Tool-watch simplicity, tegimented steel', 440000, 'watch-sinn-556', '2026-11-19 22:22:27.575849+00', '2026-11-19 22:22:27.575849+00');
INSERT INTO public.catalog VALUES ('736680c6-e79f-48f7-806c-8520371649a2', 'Sinn 104', 'Pilot''s chronograph, oil-filled models available', 470000, 'watch-sinn-104', '2026-11-19 22:22:27.656542+00', '2026-11-19 22:22:27.656542+00');
INSERT INTO public.catalog VALUES ('11896b66-7b42-4dda-835a-850b445b4d23', 'Zodiac Super Sea Wolf', 'Compressor-case dive watch heritage', 450000, 'watch-zodiac-super-sea-wolf', '2026-11-19 22:22:27.742702+00', '2026-11-19 22:22:27.742702+00');
INSERT INTO public.catalog VALUES ('27a8b3c9-900b-4e78-ba8d-3cfa63f0cf5f', 'Zodiac Olympos', 'Integrated-bracelet sports watch', 470000, 'watch-zodiac-olympos', '2026-11-19 22:22:27.812158+00', '2026-11-19 22:22:27.812158+00');
INSERT INTO public.catalog VALUES ('f9d1d215-151d-4a0a-960a-897fb4994a63', 'Movado Museum', 'Dot dial designed by Nathan George Horwitt', 440000, 'watch-movado-museum', '2026-11-19 22:22:27.887908+00', '2026-11-19 22:22:27.887908+00');
INSERT INTO public.catalog VALUES ('732f78ea-ce41-45f2-adb8-dfe4373275d3', 'Movado Bold', 'Minimalist sunray dial, bold case', 430000, 'watch-movado-bold', '2026-11-19 22:22:27.96174+00', '2026-11-19 22:22:27.96174+00');
INSERT INTO public.catalog VALUES ('96f9636b-8f92-4aca-a33c-03c1843f68cd', 'Frederique Constant Classics', 'Heart-beat open dial dress watch', 450000, 'watch-frederiqueconstant-classics', '2026-11-19 22:22:28.038108+00', '2026-11-19 22:22:28.038108+00');
INSERT INTO public.catalog VALUES ('85702f82-a7c1-45ef-849c-6feba3092383', 'Frederique Constant Highlife', 'Integrated-bracelet sports watch', 470000, 'watch-frederiqueconstant-highlife', '2026-11-19 22:22:28.116303+00', '2026-11-19 22:22:28.116303+00');
INSERT INTO public.catalog VALUES ('b17cf0cb-9bf7-4e89-b2ae-b18fc9fb41a0', 'Alpina Alpiner', 'Mountaineering-inspired field watch', 440000, 'watch-alpina-alpiner', '2026-11-19 22:22:28.188091+00', '2026-11-19 22:22:28.188091+00');
INSERT INTO public.catalog VALUES ('650a4d7f-1c3d-4d21-97f2-60211cac2213', 'Alpina Startimer', 'Pilot''s watch, oversized crown', 450000, 'watch-alpina-startimer', '2026-11-19 22:22:28.270612+00', '2026-11-19 22:22:28.270612+00');
INSERT INTO public.catalog VALUES ('ed2d780c-7e76-4cc9-9e97-8da25602132f', 'Eberhard & Co Scafograf', 'Vintage dive watch reissue', 460000, 'watch-eberhard-scafograf', '2026-11-19 22:22:28.348129+00', '2026-11-19 22:22:28.348129+00');
INSERT INTO public.catalog VALUES ('7cc58d90-18dd-4a16-949d-d725fee0eb95', 'Eberhard & Co Extra-fort', 'Chronograph with railway minute track', 480000, 'watch-eberhard-extrafort', '2026-11-19 22:22:28.425961+00', '2026-11-19 22:22:28.425961+00');
INSERT INTO public.catalog VALUES ('1b4b9347-895b-4718-a296-83f642bc2155', 'Perrelet Turbine', 'Rotating turbine rotor visible on dial', 500000, 'watch-perrelet-turbine', '2026-11-19 22:22:28.50546+00', '2026-11-19 22:22:28.50546+00');
INSERT INTO public.catalog VALUES ('860bc31e-bd63-4cc9-b41a-7b42bd83b496', 'Perrelet First Class', 'Skeletonized aviation-inspired case', 520000, 'watch-perrelet-first-class', '2026-11-19 22:22:28.582611+00', '2026-11-19 22:22:28.582611+00');
INSERT INTO public.catalog VALUES ('37ad5f09-bff4-40f8-b86b-45442626a609', 'Corum Admiral', 'Nautical flag motifs, pennant-shaped indices', 490000, 'watch-corum-admiral', '2026-11-19 22:22:28.657499+00', '2026-11-19 22:22:28.657499+00');
INSERT INTO public.catalog VALUES ('1a864dfa-2be2-44f7-a944-802b28f52c31', 'Corum Bubble', 'Oversized domed crystal case', 460000, 'watch-corum-bubble', '2026-11-19 22:22:28.731568+00', '2026-11-19 22:22:28.731568+00');
INSERT INTO public.catalog VALUES ('6e24662b-9167-456e-81d4-cf0e90b86d0f', 'Chronoswiss Regulator', 'Separated hour and minute sub-dials', 530000, 'watch-chronoswiss-regulator', '2026-11-19 22:22:28.807236+00', '2026-11-19 22:22:28.807236+00');
INSERT INTO public.catalog VALUES ('605f929c-b20a-49c4-ac03-84ff5728afc3', 'Chronoswiss Timemaster', 'Fluted bezel, screw-down crown', 500000, 'watch-chronoswiss-timemaster', '2026-11-19 22:22:28.876887+00', '2026-11-19 22:22:28.876887+00');
INSERT INTO public.catalog VALUES ('e7db285f-778f-4773-9db9-319a0bb005f5', 'Maurice Lacroix Aikon', 'Integrated-bracelet steel sports watch', 450000, 'watch-mauricelacroix-aikon', '2026-11-19 22:22:30.009798+00', '2026-11-19 22:22:30.009798+00');
INSERT INTO public.catalog VALUES ('c42d02a1-ecd8-4182-b21e-9780d508ded8', 'Maurice Lacroix Masterpiece', 'Skeletonized hand-wound movement', 520000, 'watch-mauricelacroix-masterpiece', '2026-11-19 22:22:30.082194+00', '2026-11-19 22:22:30.082194+00');
INSERT INTO public.catalog VALUES ('9af08111-83bd-4bb2-8799-89b065ff99a9', 'Raymond Weil Freelancer', 'Openworked automatic dress watch', 440000, 'watch-raymondweil-freelancer', '2026-11-19 22:22:30.152047+00', '2026-11-19 22:22:30.152047+00');
INSERT INTO public.catalog VALUES ('ed165d77-c735-4cdf-bd71-6a4b25096ad8', 'Raymond Weil Tango', 'Sporty three-hand steel watch', 430000, 'watch-raymondweil-tango', '2026-11-19 22:22:30.223836+00', '2026-11-19 22:22:30.223836+00');
INSERT INTO public.catalog VALUES ('01f28f7d-5023-4fb7-8eeb-ebe93e8bda8f', 'Mido Ocean Star', 'Diver''s watch with helium-safe construction', 440000, 'watch-mido-ocean-star', '2026-11-19 22:22:30.302232+00', '2026-11-19 22:22:30.302232+00');
INSERT INTO public.catalog VALUES ('a610ddc6-7239-4bbe-b4d1-c47b6c2f8c75', 'Mido Commander', 'Day-date dress watch, fluted bezel', 450000, 'watch-mido-commander', '2026-11-19 22:22:30.385512+00', '2026-11-19 22:22:30.385512+00');


--
-- Data for Name: flyway_schema_history; Type: TABLE DATA; Schema: public; Owner: catalog
--

INSERT INTO public.flyway_schema_history VALUES (1, '1', 'create catalog table', 'SQL', 'V1__create_catalog_table.sql', 730640991, 'catalog', '2026-11-16 19:40:17.26961', 202, true);


--
-- PostgreSQL database dump complete
--

\unrestrict Cz68VjUFAtpiBXApHYMm5y78IVSg0T6s5mafm1Gr7gANe1WZ5udexZRFAVTmO8d

