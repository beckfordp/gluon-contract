--
-- PostgreSQL database dump
--

\restrict eJiM7hWPRwXDgchXrlvDFid8ZJBERNSAaM2ekHGAoeOzDg88OEC96Tx5fKsmoSG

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
-- Data for Name: flyway_schema_history; Type: TABLE DATA; Schema: public; Owner: order
--

INSERT INTO public.flyway_schema_history VALUES (1, '1', 'create order table', 'SQL', 'V1__create_order_table.sql', -924985990, 'order', '2026-11-16 19:40:16.421089', 84, true);
INSERT INTO public.flyway_schema_history VALUES (2, '2', 'add order status check', 'SQL', 'V2__add_order_status_check.sql', 1165267876, 'order', '2026-11-16 19:40:16.904733', 39, true);
INSERT INTO public.flyway_schema_history VALUES (3, '3', 'create order items', 'SQL', 'V3__create_order_items.sql', -817099107, 'order', '2026-11-16 19:40:17.145915', 106, true);
INSERT INTO public.flyway_schema_history VALUES (4, '4', 'add order items fk', 'SQL', 'V4__add_order_items_fk.sql', -2141767870, 'order', '2026-11-16 19:40:17.402362', 21, true);
INSERT INTO public.flyway_schema_history VALUES (5, '5', 'add order items checks', 'SQL', 'V5__add_order_items_checks.sql', 913432157, 'order', '2026-11-16 19:40:17.475191', 18, true);
INSERT INTO public.flyway_schema_history VALUES (6, '6', 'add payment status values', 'SQL', 'V6__add_payment_status_values.sql', 387416846, 'order', '2026-11-16 19:40:17.637554', 88, true);
INSERT INTO public.flyway_schema_history VALUES (7, '7', 'create outbox events', 'SQL', 'V7__create_outbox_events.sql', 191328996, 'order', '2026-11-16 19:40:17.806073', 107, true);
INSERT INTO public.flyway_schema_history VALUES (8, '8', 'add cancelled status', 'SQL', 'V8__add_cancelled_status.sql', -826422348, 'order', '2026-11-16 19:40:17.956029', 17, true);
INSERT INTO public.flyway_schema_history VALUES (9, '9', 'add shipping address and authorized status', 'SQL', 'V9__add_shipping_address_and_authorized_status.sql', -1193377898, 'order', '2026-11-16 19:40:18.054277', 9, true);
INSERT INTO public.flyway_schema_history VALUES (10, '10', 'add dispatched status', 'SQL', 'V10__add_dispatched_status.sql', 274305897, 'order', '2026-11-16 19:40:18.206672', 9, true);
INSERT INTO public.flyway_schema_history VALUES (11, '11', 'add dispatch failed status', 'SQL', 'V11__add_dispatch_failed_status.sql', -1399508821, 'order', '2026-11-16 19:40:18.402096', 7, true);
INSERT INTO public.flyway_schema_history VALUES (12, '12', 'create order reconciliation', 'SQL', 'V12__create_order_reconciliation.sql', -1297910345, 'order', '2026-11-16 19:40:18.527031', 27, true);
INSERT INTO public.flyway_schema_history VALUES (13, '13', 'retire legacy order statuses', 'SQL', 'V13__retire_legacy_order_statuses.sql', 98270102, 'order', '2026-11-16 19:40:18.800832', 99, true);
INSERT INTO public.flyway_schema_history VALUES (14, '14', 'create order cancellation audit', 'SQL', 'V14__create_order_cancellation_audit.sql', -2048666407, 'order', '2026-11-16 19:40:18.977408', 43, true);
INSERT INTO public.flyway_schema_history VALUES (15, '15', 'extend order reconciliation', 'SQL', 'V15__extend_order_reconciliation.sql', 561770882, 'order', '2026-11-16 19:40:19.116035', 133, true);
INSERT INTO public.flyway_schema_history VALUES (16, '16', 'add order guest email', 'SQL', 'V16__add_order_guest_email.sql', 1791040336, 'order', '2026-11-16 19:40:19.380704', 26, true);


--
-- Data for Name: order; Type: TABLE DATA; Schema: public; Owner: order
--

INSERT INTO public."order" VALUES ('aa615e69-9e4d-4af5-814e-8ae5c64d2b0c', 'd48f5e4c-47fb-4f43-9486-6da7c4349416', 2450000, 'authorized', '2026-11-19 22:22:42.133366+00', '2026-11-19 22:22:42.133366+00', '{"city": "London", "line1": "1 Demo Street", "line2": null, "country": "GB", "postalCode": "EC1A 1BB"}', NULL);
INSERT INTO public."order" VALUES ('c2193548-122a-4916-9035-eda88690e6fb', 'bcdf779d-e0dc-4275-b32f-ce1c46e982ed', 2650000, 'authorized', '2026-11-19 22:22:43.605581+00', '2026-11-19 22:22:43.605581+00', '{"city": "London", "line1": "1 Demo Street", "line2": null, "country": "GB", "postalCode": "EC1A 1BB"}', NULL);
INSERT INTO public."order" VALUES ('49a5dc3d-3e7e-4a9d-8c78-a5394c03ee9a', '838a3da6-5e09-4143-b60c-5d93ba72a9bc', 440000, 'confirmed', '2026-11-19 22:22:44.988299+00', '2026-11-19 22:22:47.469357+00', '{"city": "London", "line1": "1 Demo Street", "line2": null, "country": "GB", "postalCode": "EC1A 1BB"}', NULL);
INSERT INTO public."order" VALUES ('453a9014-8992-4acb-97a1-7601e4f88742', 'd48f5e4c-47fb-4f43-9486-6da7c4349416', 450000, 'cancelled', '2026-11-19 22:22:48.59274+00', '2026-11-19 22:22:49.811303+00', '{"city": "London", "line1": "1 Demo Street", "line2": null, "country": "GB", "postalCode": "EC1A 1BB"}', NULL);
INSERT INTO public."order" VALUES ('eca304b9-84ae-49c2-a1a8-77dd21dd8f8d', 'bcdf779d-e0dc-4275-b32f-ce1c46e982ed', 3100000, 'payment_failed', '2026-11-19 22:22:50.02691+00', '2026-11-19 22:22:52.483974+00', '{"city": "London", "line1": "1 Demo Street", "line2": null, "country": "GB", "postalCode": "EC1A 1BB"}', NULL);
INSERT INTO public."order" VALUES ('9389444b-0196-49d4-ae92-20dd04ef7144', '838a3da6-5e09-4143-b60c-5d93ba72a9bc', 2850000, 'dispatch_failed', '2026-11-19 22:22:53.794317+00', '2026-11-19 22:22:54.827948+00', '{"city": "London", "line1": "1 Demo Street", "line2": null, "country": "GB", "postalCode": "EC1A 1BB"}', NULL);
INSERT INTO public."order" VALUES ('9dd077fa-4e00-4e2b-965c-610d62f236e2', '8442fcc0-a47c-4708-8004-40877e83b905', 440000, 'authorized', '2026-11-19 22:23:16.964126+00', '2026-11-19 22:23:16.964126+00', '{"city": "London", "line1": "1 Acceptance Way", "line2": null, "country": "GB", "postalCode": "EC1A 1BB"}', 'acceptance-1795126996557-5he1ee@gluon.test');
INSERT INTO public."order" VALUES ('4276d9c9-997a-4c03-bdac-ce81acb874c3', '7b210b10-deed-4aa1-921c-83e34d2ff275', 430000, 'authorized', '2026-11-19 22:23:18.99294+00', '2026-11-19 22:23:18.99294+00', '{"city": "London", "line1": "1 Acceptance Way", "line2": null, "country": "GB", "postalCode": "EC1A 1BB"}', 'acceptance-1795126998049-9spyik@gluon.test');
INSERT INTO public."order" VALUES ('1aa1486e-6543-48b6-ad4b-4c6d32b6f595', '727aa102-1a4c-4726-81e1-51d12e3eafd7', 430000, 'authorized', '2026-11-19 22:23:20.267403+00', '2026-11-19 22:23:20.267403+00', '{"city": "London", "line1": "1 Acceptance Way", "line2": null, "country": "GB", "postalCode": "EC1A 1BB"}', 'acceptance-1795126999820-dnytyn@gluon.test');


--
-- Data for Name: order_cancellation_audit; Type: TABLE DATA; Schema: public; Owner: order
--

INSERT INTO public.order_cancellation_audit VALUES ('453a9014-8992-4acb-97a1-7601e4f88742', 'customer', 'd48f5e4c-47fb-4f43-9486-6da7c4349416', 'customer', '2026-11-19 22:22:49.811303+00');


--
-- Data for Name: order_items; Type: TABLE DATA; Schema: public; Owner: order
--

INSERT INTO public.order_items VALUES ('f5c834c4-e586-4b99-a6d8-6a640462e35c', 'aa615e69-9e4d-4af5-814e-8ae5c64d2b0c', 'watch-alange-1815', 'A. Lange & Sohne 1815', 2450000, 1);
INSERT INTO public.order_items VALUES ('1be7af50-9543-4b8a-bdc1-4806f8d37a8c', 'c2193548-122a-4916-9035-eda88690e6fb', 'watch-alange-saxonia', 'A. Lange & Sohne Saxonia', 2650000, 1);
INSERT INTO public.order_items VALUES ('bba759cf-dd8d-4528-985b-06f4f901318d', '49a5dc3d-3e7e-4a9d-8c78-a5394c03ee9a', 'watch-alpina-alpiner', 'Alpina Alpiner', 440000, 1);
INSERT INTO public.order_items VALUES ('44b7d7d1-8514-431c-b66e-79867bd41f3b', '453a9014-8992-4acb-97a1-7601e4f88742', 'watch-alpina-startimer', 'Alpina Startimer', 450000, 1);
INSERT INTO public.order_items VALUES ('029a87c5-f14c-420f-b9bb-f39c75aeadd6', 'eca304b9-84ae-49c2-a1a8-77dd21dd8f8d', 'watch-ap-code-1159', 'Audemars Piguet Code 11.59', 3100000, 1);
INSERT INTO public.order_items VALUES ('94648338-5789-4b80-83f8-0967cc58bf6e', '9389444b-0196-49d4-ae92-20dd04ef7144', 'watch-ap-royal-oak', 'Audemars Piguet Royal Oak', 2850000, 1);
INSERT INTO public.order_items VALUES ('c76cad6d-6843-42f2-b2fb-9bd4b9619071', '9dd077fa-4e00-4e2b-965c-610d62f236e2', 'watch-mido-ocean-star', 'Mido Ocean Star', 440000, 1);
INSERT INTO public.order_items VALUES ('32cf7828-01d6-4094-bc74-6b5f3a6e4b9f', '4276d9c9-997a-4c03-bdac-ce81acb874c3', 'watch-movado-bold', 'Movado Bold', 430000, 1);
INSERT INTO public.order_items VALUES ('5b667744-ba4b-4dba-9069-0544e4bea86a', '1aa1486e-6543-48b6-ad4b-4c6d32b6f595', 'watch-movado-bold', 'Movado Bold', 430000, 1);


--
-- Data for Name: order_reconciliation; Type: TABLE DATA; Schema: public; Owner: order
--

INSERT INTO public.order_reconciliation VALUES ('eca304b9-84ae-49c2-a1a8-77dd21dd8f8d', 'capture_failed', '2026-11-19 22:22:52.483974+00', 'open', NULL, NULL, NULL);


--
-- Data for Name: outbox_events; Type: TABLE DATA; Schema: public; Owner: order
--

INSERT INTO public.outbox_events VALUES ('fe811ed6-2390-4aec-bf1d-2c2d5f5c4095', '49a5dc3d-3e7e-4a9d-8c78-a5394c03ee9a', '{"source": "order-service", "eventId": "840be0ee-6f8b-4f6c-8855-b9afe33b0625", "payload": {"orderId": "49a5dc3d-3e7e-4a9d-8c78-a5394c03ee9a", "timestamp": "2026-11-19T22:22:47.469036Z", "customerId": "838a3da6-5e09-4143-b60c-5d93ba72a9bc"}, "eventType": "OrderConfirmed", "timestamp": "2026-11-19T22:22:47.472218Z", "correlationId": "49a5dc3d-3e7e-4a9d-8c78-a5394c03ee9a"}', '00-4848024c0b485d89312b4c6affd0804b-e98217e96356fcdb-03', '49a5dc3d-3e7e-4a9d-8c78-a5394c03ee9a', '2026-11-19 22:22:47.469357+00');
INSERT INTO public.outbox_events VALUES ('97b17073-6445-417c-9af0-70241471ed18', '453a9014-8992-4acb-97a1-7601e4f88742', '{"source": "order-service", "eventId": "2d86255c-b4b3-4542-a92a-af0f6869174d", "payload": {"actor": {"id": "d48f5e4c-47fb-4f43-9486-6da7c4349416", "type": "customer"}, "reason": "customer", "orderId": "453a9014-8992-4acb-97a1-7601e4f88742", "timestamp": "2026-11-19T22:22:49.810938Z", "customerId": "d48f5e4c-47fb-4f43-9486-6da7c4349416"}, "eventType": "OrderCancelled", "timestamp": "2026-11-19T22:22:49.813438Z", "correlationId": "453a9014-8992-4acb-97a1-7601e4f88742"}', '00-ac3597bd8510f03864896444082b222e-39169644e9cb309a-03', '453a9014-8992-4acb-97a1-7601e4f88742', '2026-11-19 22:22:49.811303+00');
INSERT INTO public.outbox_events VALUES ('57d4429c-5a55-4399-b29c-cdf79edfcd44', 'eca304b9-84ae-49c2-a1a8-77dd21dd8f8d', '{"source": "order-service", "eventId": "55f6a591-99c8-4587-ba07-a88b5d4fa0d8", "payload": {"reason": "capture_failed", "orderId": "eca304b9-84ae-49c2-a1a8-77dd21dd8f8d", "timestamp": "2026-11-19T22:22:52.483634Z", "customerId": "bcdf779d-e0dc-4275-b32f-ce1c46e982ed"}, "eventType": "OrderPaymentFailed", "timestamp": "2026-11-19T22:22:52.488334Z", "correlationId": "eca304b9-84ae-49c2-a1a8-77dd21dd8f8d"}', '00-d68792a2dbd3d26c7e1f800d6b537774-d62dfae0b572877a-03', 'eca304b9-84ae-49c2-a1a8-77dd21dd8f8d', '2026-11-19 22:22:52.483974+00');
INSERT INTO public.outbox_events VALUES ('9e72256b-3caa-4225-975e-d1320545be5a', 'a8343952-4a40-4680-af9d-18d197e7b458', '{"source": "order-service", "eventId": "df11150e-1d65-48fe-b67f-ee7e81fc6a05", "payload": {"actor": {"id": "6308cc06-2fd6-414d-ade0-c1a8db3cadb6", "type": "customer"}, "reason": "customer", "orderId": "a8343952-4a40-4680-af9d-18d197e7b458", "timestamp": "2026-11-19T22:23:06.567473Z", "customerId": "6308cc06-2fd6-414d-ade0-c1a8db3cadb6"}, "eventType": "OrderCancelled", "timestamp": "2026-11-19T22:23:06.571775Z", "correlationId": "a8343952-4a40-4680-af9d-18d197e7b458"}', '00-10d1751c63f7fcc55af8a5d663bea2d4-4ff917db385394b8-03', 'a8343952-4a40-4680-af9d-18d197e7b458', '2026-11-19 22:23:06.567828+00');
INSERT INTO public.outbox_events VALUES ('c1e0eb79-cb05-4b29-ab3b-84530b3b9f75', '60eb1947-2860-49a2-bef4-1d7ef9b347be', '{"source": "order-service", "eventId": "f7951eb7-df28-4ff4-aaf3-7337bf827105", "payload": {"actor": {"id": "a593ea7e-8a7c-4145-adc2-0ddeb02df72e", "type": "customer"}, "reason": "customer", "orderId": "60eb1947-2860-49a2-bef4-1d7ef9b347be", "timestamp": "2026-11-19T22:23:14.152412Z", "customerId": "a593ea7e-8a7c-4145-adc2-0ddeb02df72e"}, "eventType": "OrderCancelled", "timestamp": "2026-11-19T22:23:14.161806Z", "correlationId": "60eb1947-2860-49a2-bef4-1d7ef9b347be"}', '00-92f45b0fa4b480609416692a6369e246-bed851f13ae2b133-03', '60eb1947-2860-49a2-bef4-1d7ef9b347be', '2026-11-19 22:23:14.153926+00');
INSERT INTO public.outbox_events VALUES ('7b332b35-fd7b-4482-bd43-386d53836741', '5831041e-ce6c-4699-8750-e5eb0193ed2c', '{"source": "order-service", "eventId": "35b58287-e35b-453d-9baa-4b1c501c591c", "payload": {"actor": {"id": "ce744a33-7f58-484f-9b33-f03c538dcb9d", "type": "customer"}, "reason": "customer", "orderId": "5831041e-ce6c-4699-8750-e5eb0193ed2c", "timestamp": "2026-11-19T22:23:18.069523Z", "customerId": "ce744a33-7f58-484f-9b33-f03c538dcb9d"}, "eventType": "OrderCancelled", "timestamp": "2026-11-19T22:23:18.071499Z", "correlationId": "5831041e-ce6c-4699-8750-e5eb0193ed2c"}', '00-7b6a8bc9e9cf048a4756918a57986675-1d82bd7629edbf6f-03', '5831041e-ce6c-4699-8750-e5eb0193ed2c', '2026-11-19 22:23:18.06995+00');
INSERT INTO public.outbox_events VALUES ('b4874aa3-4e43-4b15-ba00-c04f6dbe04f3', 'f763c236-ec13-41be-bd6e-c07af63717dc', '{"source": "order-service", "eventId": "89cd6cbd-7413-4aed-95f9-3e3c77435890", "payload": {"actor": {"id": "8862f247-ab75-4641-8ede-c81280d4bee3", "type": "customer"}, "reason": "customer", "orderId": "f763c236-ec13-41be-bd6e-c07af63717dc", "timestamp": "2026-11-19T22:23:21.978109Z", "customerId": "8862f247-ab75-4641-8ede-c81280d4bee3"}, "eventType": "OrderCancelled", "timestamp": "2026-11-19T22:23:21.980759Z", "correlationId": "f763c236-ec13-41be-bd6e-c07af63717dc"}', '00-ecf90a03216bc6df28b8ba57c04dc15b-b4d545c9ea42ed8c-03', 'f763c236-ec13-41be-bd6e-c07af63717dc', '2026-11-19 22:23:21.978576+00');
INSERT INTO public.outbox_events VALUES ('ef163a1c-c8fd-4c09-9325-325ee41ef64c', '592ab5f3-7c3c-4ecc-914c-5e779c09baaf', '{"source": "order-service", "eventId": "02e2f6aa-d5d7-4f14-90a6-54a45762d52f", "payload": {"orderId": "592ab5f3-7c3c-4ecc-914c-5e779c09baaf", "timestamp": "2026-11-19T22:23:28.611155Z", "customerId": "b331c340-6380-42d2-9313-9e28115d31f7"}, "eventType": "OrderConfirmed", "timestamp": "2026-11-19T22:23:28.619474Z", "correlationId": "592ab5f3-7c3c-4ecc-914c-5e779c09baaf"}', '00-fef37bcf985fe9478a1ff6cf6c55ddb7-fc628fba6258d331-03', '592ab5f3-7c3c-4ecc-914c-5e779c09baaf', '2026-11-19 22:23:28.614722+00');
INSERT INTO public.outbox_events VALUES ('5719fd8d-1b7a-41c0-b8a6-b24c105c68b5', 'ec9c2461-49ee-4710-9cad-94d37c8fb752', '{"source": "order-service", "eventId": "97d5fee9-91c8-44f9-a68c-7d3ee67316c0", "payload": {"orderId": "ec9c2461-49ee-4710-9cad-94d37c8fb752", "timestamp": "2026-11-19T22:23:44.155773Z", "customerId": "a8a3bc5c-0509-4565-a759-e6a128276662"}, "eventType": "OrderConfirmed", "timestamp": "2026-11-19T22:23:44.159094Z", "correlationId": "ec9c2461-49ee-4710-9cad-94d37c8fb752"}', '00-2e1b3d219e4f0cbcb8cb115f26845d3d-3a4d3c4b7c300704-03', 'ec9c2461-49ee-4710-9cad-94d37c8fb752', '2026-11-19 22:23:44.156146+00');
INSERT INTO public.outbox_events VALUES ('af0d6d9f-9ced-47f8-94b9-7802b5ccc517', 'f375744c-00ff-4b2a-b7d0-8daefecc3ba0', '{"source": "order-service", "eventId": "091f5c91-b7d6-44a6-92b9-368df2bbd653", "payload": {"orderId": "f375744c-00ff-4b2a-b7d0-8daefecc3ba0", "timestamp": "2026-11-19T22:23:48.665544Z", "customerId": "50faf1e0-bab9-48cc-9a45-24c144f2a753"}, "eventType": "OrderConfirmed", "timestamp": "2026-11-19T22:23:48.669590Z", "correlationId": "f375744c-00ff-4b2a-b7d0-8daefecc3ba0"}', '00-2314d74211f9218118ab911dd50c426c-de9b1b300ad77a67-03', 'f375744c-00ff-4b2a-b7d0-8daefecc3ba0', '2026-11-19 22:23:48.665824+00');
INSERT INTO public.outbox_events VALUES ('5e914715-52bf-47f6-92bc-7ad53a062845', '2952e53e-ebbd-48dc-ba55-2617b199ea6d', '{"source": "order-service", "eventId": "51e81ab4-c468-4fb3-b632-c5f287451b6b", "payload": {"reason": "capture_failed", "orderId": "2952e53e-ebbd-48dc-ba55-2617b199ea6d", "timestamp": "2026-11-19T22:23:53.688501Z", "customerId": "2bbdeccf-0b99-464e-bed3-4618ffc8289a"}, "eventType": "OrderPaymentFailed", "timestamp": "2026-11-19T22:23:53.698833Z", "correlationId": "2952e53e-ebbd-48dc-ba55-2617b199ea6d"}', '00-c5fbcf7d32587c3a5212a2ecb39fae86-3b990c04a9989c93-03', '2952e53e-ebbd-48dc-ba55-2617b199ea6d', '2026-11-19 22:23:53.688987+00');
INSERT INTO public.outbox_events VALUES ('d7f1505e-971f-4b95-b47a-0751878accff', '6e46d990-0190-4499-9a09-e81f00b8d748', '{"source": "order-service", "eventId": "52250cab-2378-466b-b707-7c2fae55724c", "payload": {"actor": {"id": "dev-operator", "type": "operator"}, "reason": "operator", "orderId": "6e46d990-0190-4499-9a09-e81f00b8d748", "timestamp": "2026-11-19T22:23:55.469819Z", "customerId": "abd92f64-12bc-4bf9-a566-5368156859c7"}, "eventType": "OrderCancelled", "timestamp": "2026-11-19T22:23:55.479788Z", "correlationId": "6e46d990-0190-4499-9a09-e81f00b8d748"}', '00-fa669d97c92f9d50fc8b796cca0643e9-d70a5e52a2a8affa-03', '6e46d990-0190-4499-9a09-e81f00b8d748', '2026-11-19 22:23:55.470541+00');
INSERT INTO public.outbox_events VALUES ('280396ec-40e5-40c3-9f6f-9f24a0e856af', '781b93eb-3f6d-408f-b53a-09a872ffd334', '{"source": "order-service", "eventId": "b8557fc9-387f-4c8f-a6f3-593f31e83e72", "payload": {"orderId": "781b93eb-3f6d-408f-b53a-09a872ffd334", "timestamp": "2026-11-19T22:24:03.443127Z", "customerId": "c146f52b-0674-4bf2-918f-b8f12018477d"}, "eventType": "OrderConfirmed", "timestamp": "2026-11-19T22:24:03.450738Z", "correlationId": "781b93eb-3f6d-408f-b53a-09a872ffd334"}', '00-4c30142a69e7480b1bf22cb1427d9bf7-974124ae6a3e8d63-03', '781b93eb-3f6d-408f-b53a-09a872ffd334', '2026-11-19 22:24:03.443705+00');
INSERT INTO public.outbox_events VALUES ('b4ba6027-3c69-49f8-86d9-5d7a608a0d73', 'db6e5b44-2322-469f-9df6-2296b9e40569', '{"source": "order-service", "eventId": "46de7462-fe00-4eb6-8cd3-edc0727c2b6e", "payload": {"actor": {"id": "payment-service", "type": "system"}, "reason": "auth_expired", "orderId": "db6e5b44-2322-469f-9df6-2296b9e40569", "timestamp": "2026-11-19T22:24:03.496756Z", "customerId": "092d93c9-a46a-44af-a03e-ad4904be6b02"}, "eventType": "OrderCancelled", "timestamp": "2026-11-19T22:24:03.503917Z", "correlationId": "db6e5b44-2322-469f-9df6-2296b9e40569"}', '00-c0f44801b076c02c7ced2954251272ed-7e55e5d4b8844819-03', 'db6e5b44-2322-469f-9df6-2296b9e40569', '2026-11-19 22:24:03.497057+00');
INSERT INTO public.outbox_events VALUES ('366d324b-c6f3-4589-ad42-7b727c2585c1', '57492b46-0b2c-43b3-958c-6f5320621f39', '{"source": "order-service", "eventId": "26194fcb-f659-4342-b8b3-50acc8e10b9e", "payload": {"reason": "capture_failed", "orderId": "57492b46-0b2c-43b3-958c-6f5320621f39", "timestamp": "2026-11-19T22:24:09.978083Z", "customerId": "a41fb9f9-6bcd-4039-9556-bbce3e1cb704"}, "eventType": "OrderPaymentFailed", "timestamp": "2026-11-19T22:24:09.979771Z", "correlationId": "57492b46-0b2c-43b3-958c-6f5320621f39"}', '00-00fd491fe853d349060d66ba1baed9df-838f9aa6e347a089-03', '57492b46-0b2c-43b3-958c-6f5320621f39', '2026-11-19 22:24:09.978396+00');
INSERT INTO public.outbox_events VALUES ('8fff288a-aac2-4e4a-9653-9fc0bd50bf6a', '9eaec5c8-f904-40f1-9314-5494c9d8f2e9', '{"source": "order-service", "eventId": "8552d7ff-0c75-4efe-8805-10e1a2c352b0", "payload": {"actor": {"id": "payment-service", "type": "system"}, "reason": "auth_expired", "orderId": "9eaec5c8-f904-40f1-9314-5494c9d8f2e9", "timestamp": "2026-11-19T22:24:25.025196Z", "customerId": "d0e7ae64-aa0f-4aff-9fc2-1002f738bff7"}, "eventType": "OrderCancelled", "timestamp": "2026-11-19T22:24:25.030739Z", "correlationId": "9eaec5c8-f904-40f1-9314-5494c9d8f2e9"}', '00-db44ac262012c3c10ef6a1afbc360bac-a0b276680162a240-03', '9eaec5c8-f904-40f1-9314-5494c9d8f2e9', '2026-11-19 22:24:25.025582+00');
INSERT INTO public.outbox_events VALUES ('e44f7120-92bc-43a5-aae4-1d8333fd7623', 'b6354cf2-4922-4432-b5b2-5c9e0e6908b8', '{"source": "order-service", "eventId": "c3d93d9c-838d-409b-8d4e-726dfec8cd28", "payload": {"orderId": "b6354cf2-4922-4432-b5b2-5c9e0e6908b8", "timestamp": "2026-11-19T22:24:10.030386Z", "customerId": "9b047b5f-7204-43f1-b572-e3241dc442ba"}, "eventType": "OrderConfirmed", "timestamp": "2026-11-19T22:24:10.032209Z", "correlationId": "b6354cf2-4922-4432-b5b2-5c9e0e6908b8"}', '00-3662032ac04e3bfc333dbd86aaa188be-38d467c2d7e4f570-03', 'b6354cf2-4922-4432-b5b2-5c9e0e6908b8', '2026-11-19 22:24:10.030662+00');
INSERT INTO public.outbox_events VALUES ('4f8fc63b-2a30-4e12-84ce-79b2ba9414f2', '63a983e7-7c36-47b6-836e-ceaa0ddc0ceb', '{"source": "order-service", "eventId": "2ef7918a-2bd1-4ec5-a5a7-e934cecabafa", "payload": {"actor": {"id": "eac16fe1-747e-4574-b56c-b6423036829d", "type": "customer"}, "reason": "customer", "orderId": "63a983e7-7c36-47b6-836e-ceaa0ddc0ceb", "timestamp": "2026-11-19T22:24:16.767251Z", "customerId": "eac16fe1-747e-4574-b56c-b6423036829d"}, "eventType": "OrderCancelled", "timestamp": "2026-11-19T22:24:16.773522Z", "correlationId": "63a983e7-7c36-47b6-836e-ceaa0ddc0ceb"}', '00-c9c225f24e20fcab1527bf19eff529c2-5b9e4e1dffa5644e-03', '63a983e7-7c36-47b6-836e-ceaa0ddc0ceb', '2026-11-19 22:24:16.767631+00');
INSERT INTO public.outbox_events VALUES ('62491689-c255-4eb8-a241-f2758fd5ac6a', '03bb0a91-56e2-4df2-962a-c93a8d31747a', '{"source": "order-service", "eventId": "43b1771d-567d-4b95-955b-5ada53a21ccf", "payload": {"actor": {"id": "dev-operator", "type": "operator"}, "reason": "operator", "orderId": "03bb0a91-56e2-4df2-962a-c93a8d31747a", "timestamp": "2026-11-19T22:24:20.825127Z", "customerId": "563435bc-e484-4964-8102-465b3a8480da"}, "eventType": "OrderCancelled", "timestamp": "2026-11-19T22:24:20.829801Z", "correlationId": "03bb0a91-56e2-4df2-962a-c93a8d31747a"}', '00-f277a92dad93c69c044dcd235b44c0fc-879e6e2b77a5641a-03', '03bb0a91-56e2-4df2-962a-c93a8d31747a', '2026-11-19 22:24:20.825432+00');


--
-- PostgreSQL database dump complete
--

\unrestrict eJiM7hWPRwXDgchXrlvDFid8ZJBERNSAaM2ekHGAoeOzDg88OEC96Tx5fKsmoSG

