--
-- PostgreSQL database dump
--

\restrict yhx7wLl1xicE3IVXdnGcwa0gzL72U8fM5t66ZYQbSsxVMPZOSptF89du3yPlTZb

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
-- Data for Name: user_account; Type: TABLE DATA; Schema: public; Owner: user
--

INSERT INTO public.user_account VALUES ('d48f5e4c-47fb-4f43-9486-6da7c4349416', 'ada.demo@example.com', 'pbkdf2$210000$ynPW-hv5GPmR5n9h-HpKPw$tehSsNfaOcjCIZAit4a9EGjBUOZVk2QNw0pz9ScHivc', '2026-11-19 22:22:41.266678+00');
INSERT INTO public.user_account VALUES ('bcdf779d-e0dc-4275-b32f-ce1c46e982ed', 'grace.demo@example.com', 'pbkdf2$210000$X8nw2ZSK-RifO_vtlFB3aQ$z8c5Osf3z2LzZby4AS-8RSnWUhuUVlGN84nNjbtkhIQ', '2026-11-19 22:22:41.407868+00');
INSERT INTO public.user_account VALUES ('838a3da6-5e09-4143-b60c-5d93ba72a9bc', 'alan.demo@example.com', 'pbkdf2$210000$tX4fZf_4pvOm6L-WLaiUzQ$K083MA8WRlET54taGYCeCbGm2lrTDNLCy3rLAj8xjCc', '2026-11-19 22:22:41.548521+00');
INSERT INTO public.user_account VALUES ('85d39969-ec7f-43e8-ba55-19ccb96dd64f', 'acceptance-1795126993704-nb85i7@gluon.test', 'pbkdf2$210000$05lWkAZUeK4uwNwedwnndw$aci44YiU2Am_iZKU70alrhN1TD5fTi0Vq9cBIztJT38', '2026-11-19 22:23:14.047554+00');
INSERT INTO public.user_account VALUES ('afb1306c-4a65-469b-9dad-99b7ccc1d490', 'acceptance-1795127010164-vuarnj@gluon.test', 'pbkdf2$210000$tb3EqeJyADrPd35NnAtgpA$m4-m8n39vlQK9TZmgEntMO4V15SslWozf97B_jiBcJc', '2026-11-19 22:23:30.377544+00');
INSERT INTO public.user_account VALUES ('af19ed5a-5357-486a-abd6-00dba1ffff98', 'acceptance-1795127011086-jdv3ty@gluon.test', 'pbkdf2$210000$T5B35o7hixSlSFkWjNsohQ$1_NEZhh0R--9gANKMgZBdqiRz7L4ARE_UkInzCl6MGE', '2026-11-19 22:23:31.227241+00');
INSERT INTO public.user_account VALUES ('daa5fe2b-c93c-410b-9955-5827ed472cd6', 'acceptance-1795127011984-9xqpdf@gluon.test', 'pbkdf2$210000$O2RGu0XJhASwp9ovfd0RYw$wBk7EjSro3szuEVsntiZ4-Z72rD-HJqxLv5rS-6hq_Q', '2026-11-19 22:23:32.033659+00');
INSERT INTO public.user_account VALUES ('afd205ef-472d-4240-b9fa-961c574614d0', 'acceptance-1795127013361-o0qd42@gluon.test', 'pbkdf2$210000$APpDPx7nLQXViPa8KHRVfQ$mGEBHiqH4Utsfusf5k5TMANna7bxAFbl4UFozfoR0gE', '2026-11-19 22:23:33.410842+00');
INSERT INTO public.user_account VALUES ('76cf094e-7ecc-4f6b-929b-2bc6cdd6de35', 'acceptance-1795127066502-ff26ff@gluon.test', 'pbkdf2$210000$D1iXs7LswoNvdMc2p0p7Kw$rA-Vwh4mI4dMnplkOqXe9BcXlSL0Q9xZtybMSPmA8Fg', '2026-11-19 22:24:26.734307+00');


--
-- Data for Name: auth_tokens; Type: TABLE DATA; Schema: public; Owner: user
--

INSERT INTO public.auth_tokens VALUES ('5f7ad091-412f-4f48-8c69-bb8105265bbb', 'd48f5e4c-47fb-4f43-9486-6da7c4349416', '0ccb112fb0b2ec9d9bb6db6ce2a84cb577cbaefaeb06c5e8d40638e8642471e8', 'access', '2026-11-19 23:22:41.264917+00', '2026-11-19 22:22:41.266678+00');
INSERT INTO public.auth_tokens VALUES ('9480847c-f2ad-4d7a-9366-668719678692', 'bcdf779d-e0dc-4275-b32f-ce1c46e982ed', '7217ee635ad000f6ce8e79fbce0b7d93bcaf05efa507bdd505b21e6ccda1bee8', 'access', '2026-11-19 23:22:41.407048+00', '2026-11-19 22:22:41.407868+00');
INSERT INTO public.auth_tokens VALUES ('20f132ff-ba77-45af-8599-277ab4851b22', '838a3da6-5e09-4143-b60c-5d93ba72a9bc', 'cea929e8b44507dfec6106344266a7fe18336c3a3e7af4fc791f22233fc344b7', 'access', '2026-11-19 23:22:41.547683+00', '2026-11-19 22:22:41.548521+00');
INSERT INTO public.auth_tokens VALUES ('3d40674d-12b1-4fb9-aecb-0bdb0daec5a1', '85d39969-ec7f-43e8-ba55-19ccb96dd64f', '9655007f530ed40fe0e907c98df95d4811b328c58cc0199c564594e798cfff0a', 'access', '2026-11-19 23:23:14.044073+00', '2026-11-19 22:23:14.047554+00');
INSERT INTO public.auth_tokens VALUES ('b2bfcf08-bb7d-4209-b723-e7b22ccc1fe0', '85d39969-ec7f-43e8-ba55-19ccb96dd64f', '3d568c517cea14a9a2cf7d50ce4d6e184cbf99ff155299b759eb1c7488f19e30', 'access', '2026-11-19 23:23:14.272404+00', '2026-11-19 22:23:14.273695+00');
INSERT INTO public.auth_tokens VALUES ('b5fd5b5f-031e-4548-9e92-632d00c308db', '85d39969-ec7f-43e8-ba55-19ccb96dd64f', '7b7074ef155f709836c1508bfc5758f5e1540f3e2c17c3727422e8bb07badc46', 'refresh', '2026-12-19 22:23:14.272767+00', '2026-11-19 22:23:14.273695+00');
INSERT INTO public.auth_tokens VALUES ('637c3f6e-ec13-4f43-86bb-e089aff0e785', 'afb1306c-4a65-469b-9dad-99b7ccc1d490', 'd24adfeee2ed8c148a7a5561a5fa9c6be3ceb96d36db3139e1b2e24ad3fabb80', 'access', '2026-11-19 23:23:30.374625+00', '2026-11-19 22:23:30.377544+00');
INSERT INTO public.auth_tokens VALUES ('ac33fe29-c1c6-413c-86ee-f852fa409ea5', 'af19ed5a-5357-486a-abd6-00dba1ffff98', '07a6718df8d18c7d8214b597f32dd3e5a368d7a4f2f95cf0bef4dd66bb3b3299', 'access', '2026-11-19 23:23:31.226309+00', '2026-11-19 22:23:31.227241+00');
INSERT INTO public.auth_tokens VALUES ('03cab4e1-2cfe-4398-ba19-9667b646ca1b', 'af19ed5a-5357-486a-abd6-00dba1ffff98', '14303352bb932605cda4fba2e4234cd5c2518abcbb16fb0390ef5798418374f3', 'access', '2026-11-19 23:23:31.370477+00', '2026-11-19 22:23:31.371345+00');
INSERT INTO public.auth_tokens VALUES ('b4c490a1-b311-4ebd-bc3f-b7e8d58f9cba', 'af19ed5a-5357-486a-abd6-00dba1ffff98', '56f0736ab5e668b862d3a778dfbfe865634e67a3ec8fcbf8314890141d40f9f8', 'refresh', '2026-12-19 22:23:31.370741+00', '2026-11-19 22:23:31.371345+00');
INSERT INTO public.auth_tokens VALUES ('f20f986f-ec69-4012-a74e-2c38e87af395', 'daa5fe2b-c93c-410b-9955-5827ed472cd6', '7edf61b23ae19359229beada00553c940d09c5e3f5b03244914af71a98a573cf', 'access', '2026-11-19 23:23:32.032647+00', '2026-11-19 22:23:32.033659+00');
INSERT INTO public.auth_tokens VALUES ('83b17635-66c2-43e6-b972-209fc8c84db5', 'afd205ef-472d-4240-b9fa-961c574614d0', 'dd0f57c5bd8e610c4e6f4db709e6d01fce1c092019c80437d1b0892517694740', 'access', '2026-11-19 23:23:33.410093+00', '2026-11-19 22:23:33.410842+00');
INSERT INTO public.auth_tokens VALUES ('d8d4d2e1-8368-47ea-a5a1-f85c4918e8d2', '76cf094e-7ecc-4f6b-929b-2bc6cdd6de35', '5169ea957744f9b1bc7e11f04f2e18fd87c68b75c47daa0a275b356fc5ed8f92', 'access', '2026-11-19 23:24:26.733199+00', '2026-11-19 22:24:26.734307+00');
INSERT INTO public.auth_tokens VALUES ('190d7d20-b15e-42e5-8fa2-9ef277085797', '76cf094e-7ecc-4f6b-929b-2bc6cdd6de35', '14b4fd7fb8a069abccd2a94378e6ed27fe49c7d19d0ce7b1ef098096149fdd83', 'access', '2026-11-19 23:24:27.273097+00', '2026-11-19 22:24:27.273849+00');
INSERT INTO public.auth_tokens VALUES ('58222c07-c602-4864-818c-6c9e6ae8ebf2', '76cf094e-7ecc-4f6b-929b-2bc6cdd6de35', 'fcba3b00a4420fb54e4da555ad06224c1d9d7d0bf279f476c09a095ee0db0bf6', 'refresh', '2026-12-19 22:24:27.273246+00', '2026-11-19 22:24:27.273849+00');


--
-- Data for Name: flyway_schema_history; Type: TABLE DATA; Schema: public; Owner: user
--

INSERT INTO public.flyway_schema_history VALUES (1, '1', 'create user table', 'SQL', 'V1__create_user_table.sql', -958963729, 'user', '2026-11-19 22:16:18.684269', 22, true);
INSERT INTO public.flyway_schema_history VALUES (2, '2', 'create outbox events', 'SQL', 'V2__create_outbox_events.sql', 269439775, 'user', '2026-11-19 22:16:18.876159', 6, true);


--
-- Data for Name: outbox_events; Type: TABLE DATA; Schema: public; Owner: user
--

INSERT INTO public.outbox_events VALUES ('c1bb61ff-a900-4771-875c-9bf179c05338', 'd48f5e4c-47fb-4f43-9486-6da7c4349416', '{"source": "user-service", "eventId": "516c7f87-0a1f-4636-8aff-ec0f5382a0e3", "payload": {"email": "ada.demo@example.com", "userId": "d48f5e4c-47fb-4f43-9486-6da7c4349416"}, "eventType": "UserRegistered", "timestamp": "2026-11-19T22:22:41.265586Z", "correlationId": "d48f5e4c-47fb-4f43-9486-6da7c4349416"}', '00-6ad1d0b377d89312ee7728e548ef47d8-cca9b2898aff76ee-03', 'd48f5e4c-47fb-4f43-9486-6da7c4349416', '2026-11-19 22:22:41.266678+00');
INSERT INTO public.outbox_events VALUES ('fcd8fb80-1f55-45d3-aba0-21af63413756', 'bcdf779d-e0dc-4275-b32f-ce1c46e982ed', '{"source": "user-service", "eventId": "4d5fdfa9-d35e-4133-b867-7d7d6cb8115a", "payload": {"email": "grace.demo@example.com", "userId": "bcdf779d-e0dc-4275-b32f-ce1c46e982ed"}, "eventType": "UserRegistered", "timestamp": "2026-11-19T22:22:41.407310Z", "correlationId": "bcdf779d-e0dc-4275-b32f-ce1c46e982ed"}', '00-afb54948c3a57aeeb6c8594d11f02968-11c8bdc22110c95e-03', 'bcdf779d-e0dc-4275-b32f-ce1c46e982ed', '2026-11-19 22:22:41.407868+00');
INSERT INTO public.outbox_events VALUES ('e7fc3325-139c-4a21-b62f-3a0f7afa9f6c', '838a3da6-5e09-4143-b60c-5d93ba72a9bc', '{"source": "user-service", "eventId": "47752bad-94bd-404b-9389-71aef45ff183", "payload": {"email": "alan.demo@example.com", "userId": "838a3da6-5e09-4143-b60c-5d93ba72a9bc"}, "eventType": "UserRegistered", "timestamp": "2026-11-19T22:22:41.547839Z", "correlationId": "838a3da6-5e09-4143-b60c-5d93ba72a9bc"}', '00-944e3d1996950d80573753e78bdcfe10-583ea2f081c9414e-03', '838a3da6-5e09-4143-b60c-5d93ba72a9bc', '2026-11-19 22:22:41.548521+00');
INSERT INTO public.outbox_events VALUES ('bca52422-5ac7-402a-9fa7-b67ab96004ee', '85d39969-ec7f-43e8-ba55-19ccb96dd64f', '{"source": "user-service", "eventId": "61d55fb4-a403-416e-bd96-bbad887a4d85", "payload": {"email": "acceptance-1795126993704-nb85i7@gluon.test", "userId": "85d39969-ec7f-43e8-ba55-19ccb96dd64f"}, "eventType": "UserRegistered", "timestamp": "2026-11-19T22:23:14.044533Z", "correlationId": "85d39969-ec7f-43e8-ba55-19ccb96dd64f"}', '00-8bb4e0e286c33c2724af9cb35d21a553-102d5c446c945157-03', '85d39969-ec7f-43e8-ba55-19ccb96dd64f', '2026-11-19 22:23:14.047554+00');
INSERT INTO public.outbox_events VALUES ('08bb5fb5-eb68-49a5-8cf6-0e969bf8a179', 'afb1306c-4a65-469b-9dad-99b7ccc1d490', '{"source": "user-service", "eventId": "64785a34-a979-4d2b-8f21-2a5113b6eccd", "payload": {"email": "acceptance-1795127010164-vuarnj@gluon.test", "userId": "afb1306c-4a65-469b-9dad-99b7ccc1d490"}, "eventType": "UserRegistered", "timestamp": "2026-11-19T22:23:30.375059Z", "correlationId": "afb1306c-4a65-469b-9dad-99b7ccc1d490"}', '00-8f7a8f78f6566c0923693f18f6cf0197-c639d6d2c0bc1659-03', 'afb1306c-4a65-469b-9dad-99b7ccc1d490', '2026-11-19 22:23:30.377544+00');
INSERT INTO public.outbox_events VALUES ('a486a6d7-13eb-466d-a36e-7412e3946abb', 'af19ed5a-5357-486a-abd6-00dba1ffff98', '{"source": "user-service", "eventId": "3eb2eaa3-52b0-48e9-9d3f-8a19221b8638", "payload": {"email": "acceptance-1795127011086-jdv3ty@gluon.test", "userId": "af19ed5a-5357-486a-abd6-00dba1ffff98"}, "eventType": "UserRegistered", "timestamp": "2026-11-19T22:23:31.226543Z", "correlationId": "af19ed5a-5357-486a-abd6-00dba1ffff98"}', '00-11b43423675493ce935ae633ce1cbb84-578ba3ee27a6bdc9-03', 'af19ed5a-5357-486a-abd6-00dba1ffff98', '2026-11-19 22:23:31.227241+00');
INSERT INTO public.outbox_events VALUES ('5090109f-7e42-4eef-b820-e4c4abf1cf0c', 'daa5fe2b-c93c-410b-9955-5827ed472cd6', '{"source": "user-service", "eventId": "8f17132e-9ff1-42a1-ae03-fc759ff1a063", "payload": {"email": "acceptance-1795127011984-9xqpdf@gluon.test", "userId": "daa5fe2b-c93c-410b-9955-5827ed472cd6"}, "eventType": "UserRegistered", "timestamp": "2026-11-19T22:23:32.032865Z", "correlationId": "daa5fe2b-c93c-410b-9955-5827ed472cd6"}', '00-3b3d64723d36a01e95089cf04a0f49bf-6d49ba25174effb9-03', 'daa5fe2b-c93c-410b-9955-5827ed472cd6', '2026-11-19 22:23:32.033659+00');
INSERT INTO public.outbox_events VALUES ('65663038-0fab-4f3c-9f53-01c6d9fdf02a', 'afd205ef-472d-4240-b9fa-961c574614d0', '{"source": "user-service", "eventId": "ba61ca67-92c8-45a5-ad52-21025698e82f", "payload": {"email": "acceptance-1795127013361-o0qd42@gluon.test", "userId": "afd205ef-472d-4240-b9fa-961c574614d0"}, "eventType": "UserRegistered", "timestamp": "2026-11-19T22:23:33.410280Z", "correlationId": "afd205ef-472d-4240-b9fa-961c574614d0"}', '00-9e5d09930542fe5abade171ad5c52540-4bc955f29c8fd662-03', 'afd205ef-472d-4240-b9fa-961c574614d0', '2026-11-19 22:23:33.410842+00');
INSERT INTO public.outbox_events VALUES ('cc4faa78-e219-4a4f-9a24-c02ba1010667', '76cf094e-7ecc-4f6b-929b-2bc6cdd6de35', '{"source": "user-service", "eventId": "18c1c9e7-7282-48c2-98f4-f9ebaa60bce5", "payload": {"email": "acceptance-1795127066502-ff26ff@gluon.test", "userId": "76cf094e-7ecc-4f6b-929b-2bc6cdd6de35"}, "eventType": "UserRegistered", "timestamp": "2026-11-19T22:24:26.733550Z", "correlationId": "76cf094e-7ecc-4f6b-929b-2bc6cdd6de35"}', '00-c14d9e03f080ad45cc459f64bbf2d6cb-0799cea684f5e2a7-03', '76cf094e-7ecc-4f6b-929b-2bc6cdd6de35', '2026-11-19 22:24:26.734307+00');


--
-- PostgreSQL database dump complete
--

\unrestrict yhx7wLl1xicE3IVXdnGcwa0gzL72U8fM5t66ZYQbSsxVMPZOSptF89du3yPlTZb

