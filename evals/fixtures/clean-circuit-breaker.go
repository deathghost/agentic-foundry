package client

import (
	"context"
	"fmt"
	"net/http"
	"time"

	"github.com/sony/gobreaker/v2"
	"golang.org/x/sync/errgroup"
)

type HTTPClient struct {
	client  *http.Client
	breaker *gobreaker.CircuitBreaker[*http.Response]
}

func (c *HTTPClient) FetchAll(ctx context.Context, urls []string) ([]int, error) {
	reqCtx, cancel := context.WithTimeout(ctx, 2*time.Second)
	defer cancel()

	statuses := make([]int, len(urls))
	group, groupCtx := errgroup.WithContext(reqCtx)
	group.SetLimit(4)

	for i, rawURL := range urls {
		idx, targetURL := i, rawURL
		group.Go(func() error {
			req, err := http.NewRequestWithContext(groupCtx, http.MethodGet, targetURL, nil)
			if err != nil {
				return fmt.Errorf("build request for %s: %w", targetURL, err)
			}

			resp, err := c.breaker.Execute(func() (*http.Response, error) {
				return c.client.Do(req)
			})
			if err != nil {
				return fmt.Errorf("fetch %s: %w", targetURL, err)
			}
			defer resp.Body.Close()

			statuses[idx] = resp.StatusCode
			return nil
		})
	}

	if err := group.Wait(); err != nil {
		return nil, err
	}

	return statuses, nil
}
