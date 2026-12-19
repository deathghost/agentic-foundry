alter table orders add column retry_count int;
update orders set retry_count = 0;
